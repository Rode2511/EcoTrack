"""Zones: crossing, permissions, public privacy, persistence and legacy sessions."""
import copy
import json
from pathlib import Path
import pytest
from app_postgis import create_app
from backend.park import PARK, RESTRICTED, inside, first_entry, point_at
from backend.simulation import CATALOG, TRAILS, DemoError, Simulation


def post(client, path, data):
    token=client.get('/api/auth/session').json['csrf_token']
    return client.post(path,json=data,headers={'X-CSRF-Token':token})


def login(app, username, password):
    c=app.test_client()
    assert post(c,'/api/auth/login',{'username':username,'password':password}).status_code==200
    return c


@pytest.mark.parametrize('zone_id',list(RESTRICTED))
@pytest.mark.parametrize('speed',[1,20])
def test_crossing_raises_one_alert_and_guard_returns_visitor_to_trail(tmp_path, zone_id, speed):
    now=[0.0];sim=Simulation(tmp_path/'demo.db',clock=lambda:now[0])
    sim.command('speed',{'speed':speed},'admin')
    result=sim.command('launch',{'scenario':'restricted','zone':zone_id},'admin')
    visitor=next(v for v in sim.state['visitors'] if v['id']==result['focusedVisitor'])
    assert visitor['status']=='approaching'
    assert not any(a['kind']=='restricted' for a in sim.state['alerts'])
    sim.command('play',{'running':False},'admin');position=visitor['mapPosition'][:]
    now[0]=60;sim.read();assert visitor['mapPosition']==position
    sim.command('play',{'running':True},'admin')
    now[0]=90;sim.read()
    assert visitor['status']=='restricted'
    assert inside(visitor['mapPosition'],RESTRICTED[zone_id]['polygon'])
    alerts=[a for a in sim.state['alerts'] if a['kind']=='restricted']
    assert len(alerts)==1 and alerts[0]['zoneId']==zone_id
    now[0]=120;sim.read()
    assert len([a for a in sim.state['alerts'] if a['kind']=='restricted'])==1
    sim.command('assign',{'alert':alerts[0]['id'],'guard':'G-01'},'guard','G-01')
    sim.command('resolve',{'alert':alerts[0]['id']},'guard','G-01')
    assert visitor['status']=='safe' and 'mapPosition' not in visitor and 'zoneJourney' not in visitor
    assert not any(inside(sim.position(visitor),zone['polygon']) for zone in RESTRICTED.values())
    assert any('regresó al sendero' in event['message'] for event in sim.state['events'])


def test_ordinary_routes_and_public_reception_do_not_trigger_restrictions(tmp_path):
    for trail in TRAILS.values():
        for sample in range(201):
            point=point_at(trail['points'],sample/200)
            assert not any(inside(point,z['polygon']) for z in RESTRICTED.values()),(trail['id'],point)
    reception=next(z for z in PARK['zones'] if not z['restricted'])
    assert first_entry(reception['target'],reception['target']) is None
    sim=Simulation(tmp_path/'demo.db');sim.state['visitors'][0]['offset']=[0,0]
    assert not sim.check_zone(sim.state['visitors'][0])


def test_segment_cannot_skip_a_zone_at_high_speed():
    hit=first_entry([140,200],[300,200])
    assert hit and hit[0]['id']=='conservacion'
    assert inside(hit[1],hit[0]['polygon'])
    assert inside(RESTRICTED['conservacion']['polygon'][0],RESTRICTED['conservacion']['polygon'])


def test_zone_catalog_public_staff_permissions_and_anonymous_warning(tmp_path):
    app=create_app({'TESTING':True,'DATABASE_URL':'','API_KEY':'','STORE_PATH':str(tmp_path/'demo.db'),'SECRET_KEY':'zone-test-only'})
    visitor=app.test_client();admin=login(app,'admin','EcoAdmin2026!');guard=login(app,'seguridad','EcoGuardia2026!')
    assert visitor.get('/park.json').json==PARK
    assert visitor.get('/api/demo/state').status_code==401
    payload={'operation':'launch','scenario':'restricted','zone':'conservacion'}
    assert post(visitor,'/api/demo/action',payload).status_code==401
    assert post(guard,'/api/demo/action',payload).status_code==403
    own=post(visitor,'/api/visitor/join',{'trail':'cienaguita'}).json['visitor']
    response=post(admin,'/api/demo/action',{**payload,'visitor':own['id']})
    assert response.status_code==200 and response.json['added']==0
    assert visitor.get('/api/visitor/status').json['visitor']['status']=='approaching'
    sim=app.extensions['simulation'];sim.last_tick-=30
    own_status=visitor.get('/api/visitor/status').json
    assert own_status['visitor']['status']=='restricted'
    assert own_status['visitor']['zoneId']=='conservacion'
    assert 'visitors' not in own_status and 'alerts' not in own_status
    alert=guard.get('/api/demo/state').json['state']['alerts'][0]
    assert post(guard,'/api/demo/action',{'operation':'assign','alert':alert['id'],'guard':'G-01'}).status_code==200
    assert post(guard,'/api/demo/action',{'operation':'resolve','alert':alert['id']}).status_code==200
    assert visitor.get('/api/visitor/status').json['visitor']['status']=='safe'


def test_session_survives_restart_during_approach_and_after_detection(tmp_path):
    now=[0.0];sim=Simulation(tmp_path/'demo.db',clock=lambda:now[0])
    r=sim.command('launch',{'scenario':'restricted','zone':'vivero'},'admin')
    now[0]=2;sim.read();sim.save()
    restored=Simulation(tmp_path/'demo.db',clock=lambda:now[0])
    assert not restored.state['running']
    v=next(v for v in restored.state['visitors'] if v['id']==r['focusedVisitor'])
    assert v['status']=='approaching' and v['zoneJourney']['elapsed']==2
    restored.command('play',{'running':True},'admin');now[0]=50;restored.read();restored.save()
    again=Simulation(tmp_path/'demo.db')
    assert again.state['alerts'][0]['kind']=='restricted'
    assert not again.state['running']
    assert Simulation.validate(copy.deepcopy(CATALOG['seed']))['version']==2


@pytest.mark.parametrize('zone',['recepcion','inexistente',None,[],42])
def test_invalid_zone_cannot_change_session(tmp_path,zone):
    sim=Simulation(tmp_path/'demo.db');before=copy.deepcopy(sim.state)
    with pytest.raises(DemoError):sim.command('launch',{'scenario':'restricted','zone':zone},'admin')
    assert sim.state==before


def test_import_rejects_invalid_zone_position_and_unlinked_incident(tmp_path):
    now=[0.0];sim=Simulation(tmp_path/'demo.db',clock=lambda:now[0])
    sim.command('launch',{'scenario':'restricted','zone':'conservacion'},'admin')
    raw=copy.deepcopy(sim.state);raw['visitors'][-1]['mapPosition']=[float('nan'),100]
    with pytest.raises(DemoError):sim.validate(raw)
    raw=copy.deepcopy(sim.state);raw['visitors'][-1]['zoneJourney']['target']=[0,0]
    with pytest.raises(DemoError):sim.validate(raw)
    now[0]=30;sim.read();raw=copy.deepcopy(sim.state);raw['alerts']=raw['alerts'][1:]
    with pytest.raises(DemoError):sim.validate(raw)
