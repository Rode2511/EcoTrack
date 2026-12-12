"""Permission, shared-state and simulation tests for the local version."""
import copy
import sqlite3
import pytest
from app_postgis import create_app
from backend.simulation import Simulation, DemoError, CATALOG

@pytest.fixture
def app(tmp_path):
    return create_app({'TESTING':True,'DATABASE_URL':'','API_KEY':'',
                       'STORE_PATH':str(tmp_path/'demo.sqlite3'),'SECRET_KEY':'test-key-only'})

def session(client):
    return client.get('/api/auth/session').json

def post(client,path,data):
    return client.post(path,json=data,headers={'X-CSRF-Token':session(client)['csrf_token']})

def login(app,username='admin',password='EcoAdmin2026!'):
    client=app.test_client()
    result=post(client,'/api/auth/login',{'username':username,'password':password})
    assert result.status_code==200
    return client

def action(client,operation,**data):
    return post(client,'/api/demo/action',dict(operation=operation,**data))

def test_guest_cannot_read_staff_or_control_simulation(app):
    c=app.test_client()
    assert c.get('/api/demo/state').status_code==401
    assert action(c,'launch',scenario='sos',trail='mono',count=4).status_code==401
    assert c.get('/api/visitor/status').json['visitor'] is None
    assert c.get('/data/locations.sqlite3').status_code==404
    assert c.get('/backend/demo_catalog.json').status_code==404

@pytest.mark.parametrize('operation,data',[
    ('launch',{'scenario':'sos','trail':'mono','count':2}),('play',{'running':True}),
    ('speed',{'speed':20}),('reset',{}),('settings',{'capacity':150,'speed':5}),
    ('add-visitor',{'name':'Ficticio','trail':'mono'}),('import',{'state':CATALOG['seed']})])
def test_guard_cannot_bypass_admin_permissions(app,operation,data):
    guard=login(app,'seguridad','EcoGuardia2026!')
    assert guard.get('/api/demo/state').status_code==200
    before=copy.deepcopy(app.extensions['simulation'].state)
    assert action(guard,operation,**data).status_code==403
    assert app.extensions['simulation'].state==before

def test_guard_takes_and_resolves_own_alert_only(app):
    admin=login(app);guard=login(app,'seguridad','EcoGuardia2026!')
    a=action(admin,'launch',scenario='sos',trail='mono',count=2).json['state']['alerts'][0]['id']
    assert action(guard,'resolve',alert=a).status_code==403
    assert action(guard,'assign',alert=a,guard='G-02').status_code==403
    assert action(admin,'assign',alert=a,guard='G-02').status_code==200
    assert action(guard,'assign',alert=a,guard='G-01').status_code==403
    assert action(guard,'resolve',alert=a).status_code==403
    assert action(admin,'assign',alert=a,guard='G-01').status_code==200
    assert action(guard,'resolve',alert=a).status_code==200
    assert admin.get('/api/demo/state').json['state']['alerts'][0]['state']=='resolved'
    assert action(guard,'resolve',alert=a).status_code==400

def test_anonymous_join_is_private_idempotent_and_shared(app):
    a,b=app.test_client(),app.test_client();admin=login(app)
    own=post(a,'/api/visitor/join',{'trail':'caobos'}).json['visitor']
    again=post(a,'/api/visitor/join',{'trail':'mono'}).json['visitor']
    assert again['id']==own['id'] and own['name']=='Usuario de demostración'
    assert b.get('/api/visitor/status').json['visitor'] is None
    assert 'visitors' not in a.get('/api/visitor/status').json
    assert any(v['id']==own['id'] for v in admin.get('/api/demo/state').json['state']['visitors'])
    action(admin,'reset')
    assert a.get('/api/visitor/status').json['visitor'] is None

def test_login_logout_csrf_and_credentials(app):
    c=app.test_client()
    assert c.post('/api/auth/login',json={'username':'admin','password':'EcoAdmin2026!'}).status_code==403
    assert post(c,'/api/auth/login',{'username':'admin','password':'wrong'}).status_code==401
    c=login(app)
    token=session(c)['csrf_token']
    assert c.post('/api/demo/action',json={'operation':'reset'},headers={'X-CSRF-Token':token,'Origin':'https://other.example'}).status_code==403
    assert post(c,'/api/auth/logout',{}).json['role']=='guest'
    assert c.get('/api/demo/state').status_code==401
    with sqlite3.connect(app.config['STORE_PATH']) as db:
        hashes=[r[0] for r in db.execute('SELECT password_hash FROM accounts')]
    assert all(h.startswith('scrypt:') for h in hashes)
    assert 'EcoAdmin2026!' not in hashes

def test_rate_limit(app):
    c=app.test_client()
    for _ in range(5): assert post(c,'/api/auth/login',{'username':'admin','password':'bad'}).status_code==401
    assert post(c,'/api/auth/login',{'username':'admin','password':'EcoAdmin2026!'}).status_code==429

@pytest.mark.parametrize('scenario',['normal','offtrail','sos','signal','crowd'])
def test_all_scenarios_and_restored_session(app,scenario):
    c=login(app);before=len(app.extensions['simulation'].state['visitors'])
    r=action(c,'launch',scenario=scenario,trail='mono',count=3)
    assert r.status_code==200 and len(r.json['state']['visitors'])==before+r.json['added']
    state=copy.deepcopy(r.json['state'])
    if scenario!='normal':
        a=state['alerts'][0]
        assert a['kind']==scenario
        assert action(c,'assign',alert=a['id'],guard='G-01').status_code==200
        assert action(c,'resolve',alert=a['id']).status_code==200
    assert action(c,'import',state=state).status_code==200
    assert not app.extensions['simulation'].state['running']
    restarted=create_app({'TESTING':True,'DATABASE_URL':'','STORE_PATH':app.config['STORE_PATH'],'SECRET_KEY':'test-key-only'})
    assert len(restarted.extensions['simulation'].state['visitors'])==len(state['visitors'])

def test_clock_pause_speed_and_completion(tmp_path):
    now=[0.0];sim=Simulation(tmp_path/'test.db',clock=lambda:now[0])
    sim.command('play',{'running':True},'admin')
    now[0]=10;assert sim.read()['state']['time']==10
    sim.command('speed',{'speed':20},'admin');now[0]=20
    assert sim.read()['state']['time']==210
    sim.command('play',{'running':False},'admin');now[0]=100
    assert sim.read()['state']['time']==210
    sim.command('play',{'running':True},'admin');now[0]=1000
    s=sim.read()['state'];assert any(v['status']=='finished' for v in s['visitors'])
    assert all(0<=v['progress']<=1 for v in s['visitors'])

def test_reject_invalid_actions_without_partial_mutation(app):
    c=login(app);before=copy.deepcopy(app.extensions['simulation'].state)
    for op,data in [('launch',dict(scenario='sos',trail='invalid',count=3)),('launch',dict(scenario='sos',trail='mono',count=True)),('speed',dict(speed=100)),('import',dict(state={'version':2})),('settings',dict(capacity=-1,speed=5))]:
        assert action(c,op,**data).status_code==400
    assert app.extensions['simulation'].state==before
