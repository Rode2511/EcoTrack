import time
import sqlite3
import pytest
from shapely.geometry import Polygon, LineString
from app_postgis import create_app
from backend.geofencing import GeometrySet, project

KEY='unit-test-key-not-for-deployment'
AUTH={'Authorization':'Bearer '+KEY}

@pytest.fixture
def geometry():
    # Synthetic geometry near the projection's central meridian, not park cartography.
    box=Polygon([(-79.56,8.98),(-79.54,8.98),(-79.54,9.02),(-79.56,9.02)])
    far=Polygon([(-79.559,9.017),(-79.558,9.017),(-79.558,9.018),(-79.559,9.018)])
    line=LineString([(-79.55,8.99),(-79.55,9.01)])
    power=LineString([(-79.555,8.99),(-79.555,9.01)])
    return GeometrySet(trails=[('Ruta de prueba',project(line))],layers={
        'park':project(box),'research':project(far),
        'plume':project(far),'power_lines':project(power)})

@pytest.fixture
def app(tmp_path, geometry):
    return create_app({'TESTING':True,'API_KEY':KEY,'DATABASE_URL':'',
                       'STORE_PATH':str(tmp_path/'test.sqlite3'),'GEOMETRY_PROVIDER':geometry})

@pytest.fixture
def client(app):
    return app.test_client()

def payload(**overrides):
    return dict({'device_id':'test-01','latitude':9.0,'longitude':-79.55,'accuracy':5},**overrides)

def test_demo_runs_without_postgres(tmp_path):
    app=create_app({'TESTING':True,'API_KEY':'','DATABASE_URL':'','STORE_PATH':str(tmp_path/'demo.sqlite3')})
    c=app.test_client()
    assert c.get('/').status_code==200
    health=c.get('/api/health').json
    assert health['mode']=='demo' and not health['geometry_ready']
    assert c.post('/check',json=payload()).status_code==503
    assert c.get('/api/map/users').status_code==503
    assert c.get('/app_postgis.py').status_code==404

def test_auth_blocks_header_impersonation(client):
    assert client.get('/api/map/users').status_code==401
    assert client.get('/users/locations',headers={'X-Username':'admin','X-DeviceId':'attacker'}).status_code==401
    assert client.post('/check',json=payload(),headers={'Authorization':'Bearer wrong'}).status_code==401
    assert client.post('/login',json={'username':'admin','password_hash':'a'*64}).status_code==410

@pytest.mark.parametrize('bad',[{'latitude':91},{'longitude':-181},{'latitude':'nan'},{'longitude':'Infinity'}, {'latitude':True},{'device_id':'../bad'},{'accuracy':-1},{'accuracy':'nan'}])
def test_invalid_coordinates_rejected(client,bad):
    assert client.post('/check',json=payload(**bad),headers=AUTH).status_code==400
    assert client.get('/api/map/users',headers=AUTH).json['users']==[]

def test_valid_location_persists_and_stats_agree(client):
    r=client.post('/check',json=payload(),headers=AUTH)
    assert r.status_code==200 and r.json['status']=='seguro'
    assert r.json['coverage']['complete']
    assert len(client.get('/api/map/users',headers=AUTH).json['users'])==1
    stats=client.get('/api/dashboard/stats',headers=AUTH).json
    assert stats['metrics']['visitors']==1 and stats['trails'][0]['count']==1
    client.post('/check',json=payload(latitude=9.001),headers=AUTH)
    assert len(client.get('/api/map/users',headers=AUTH).json['users'])==1

def test_outside_park_is_not_hidden_from_monitoring(client):
    r=client.post('/check',json=payload(latitude=9.05),headers=AUTH)
    assert r.json['status']=='advertencia'
    users=client.get('/api/map/users',headers=AUTH).json['users']
    assert len(users)==1 and not users[0]['is_inside_park']
    assert client.get('/api/dashboard/stats',headers=AUTH).json['metrics']['outside_park']==1

def test_power_line_priority_and_missing_layers(geometry):
    assert geometry.evaluate(9.0,-79.555)['status']=='peligro'
    del geometry.layers['research']
    r=geometry.evaluate(9.0,-79.55)
    assert r['status']=='sin_verificar' and 'research' in r['coverage']['missing_layers']

def test_poor_accuracy_cannot_report_safe(client):
    assert client.post('/check',json=payload(accuracy=100),headers=AUTH).json['status']=='sin_verificar'
    assert client.post('/check',json=payload(accuracy=None),headers=AUTH).json['status']=='sin_verificar'

def test_stale_locations_retained_then_pruned(app,client):
    client.post('/check',json=payload(),headers=AUTH)
    with sqlite3.connect(app.config['STORE_PATH']) as db:
        db.execute('UPDATE locations SET updated=?',(time.time()-120,))
    user=client.get('/api/map/users',headers=AUTH).json['users'][0]
    assert user['stale'] and user['status']=='sin_senal'
    stats=client.get('/api/dashboard/stats',headers=AUTH).json['metrics']
    assert stats['offline']==1 and stats['visitors']==0
    with sqlite3.connect(app.config['STORE_PATH']) as db:
        db.execute('UPDATE locations SET updated=?',(time.time()-90000,))
    assert client.get('/api/map/users',headers=AUTH).json['users']==[]

def test_missing_geometry_does_not_store_or_claim_safe(tmp_path):
    c=create_app({'TESTING':True,'API_KEY':KEY,'DATABASE_URL':'','STORE_PATH':str(tmp_path/'none.sqlite3')}).test_client()
    response=c.post('/check',json=payload(),headers=AUTH)
    assert response.status_code==503 and response.json['status']=='sin_verificar'
    assert c.get('/api/map/users',headers=AUTH).json['users']==[]

def test_unapproved_cors_origin_not_allowed(client):
    result=client.get('/api/map/users',headers={**AUTH,'Origin':'https://unapproved.example'})
    assert 'Access-Control-Allow-Origin' not in result.headers
    assert result.headers['Cache-Control']=='no-store'
