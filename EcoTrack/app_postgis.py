"""EcoTrack · Parque Natural Metropolitano.
Run python app_postgis.py. No PostgreSQL connection is required for the UI demo.
Real GPS endpoints require ECOTRACK_API_KEY and DATABASE_URL (verified PostGIS layers).
"""
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path
import hmac
import logging
import math
import os
import re
import sqlite3
import time
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from backend.access import install_access

class UnavailableGeometry:
    ready = False
    missing = ['park', 'research', 'plume', 'power_lines']

ROOT = Path(__file__).resolve().parent
PARK = 'Parque Natural Metropolitano de Panamá'

def create_app(test_config=None):
    app = Flask(__name__, static_folder=None)
    app.config.update(
        MAX_CONTENT_LENGTH=2*1024*1024,
        SECRET_KEY=os.environ.get('ECOTRACK_SECRET_KEY'),
        ADMIN_PASSWORD=os.environ.get('ECOTRACK_ADMIN_PASSWORD','EcoAdmin2026!'),
        GUARD_PASSWORD=os.environ.get('ECOTRACK_GUARD_PASSWORD','EcoGuardia2026!'),
        API_KEY=os.environ.get('ECOTRACK_API_KEY', ''),
        DATABASE_URL=os.environ.get('DATABASE_URL', ''),
        STORE_PATH=os.environ.get('ECOTRACK_STORE', str(ROOT / 'data' / 'locations.sqlite3')),
        LOCATION_EXPIRY_SECONDS=int(os.environ.get('LOCATION_EXPIRY_SECONDS', '60')),
        LOCATION_RETENTION_SECONDS=int(os.environ.get('LOCATION_RETENTION_SECONDS', '86400')),
        TRAIL_THRESHOLD_METERS=float(os.environ.get('TRAIL_THRESHOLD_METERS', '15')),
        POWER_LINE_THRESHOLD_METERS=float(os.environ.get('POWER_LINE_THRESHOLD_METERS', '30')),
        CORS_ORIGINS=[x.strip() for x in os.environ.get('CORS_ORIGINS', 'http://localhost:5000,http://127.0.0.1:5000').split(',') if x.strip()],
    )
    if test_config:
        app.config.update(test_config)
    CORS(app, resources={r'/api/*': {'origins': app.config['CORS_ORIGINS']}, r'/check': {'origins': app.config['CORS_ORIGINS']}, r'/users/locations': {'origins': app.config['CORS_ORIGINS']}}, allow_headers=['Content-Type', 'Authorization'], methods=['GET', 'POST', 'OPTIONS'])
    geometry = app.config.get('GEOMETRY_PROVIDER') or UnavailableGeometry()
    geometry_error = None
    if app.config['DATABASE_URL'] and not app.config.get('GEOMETRY_PROVIDER'):
        try:
            from backend.geofencing import load_postgis
            geometry = load_postgis(app.config['DATABASE_URL'])
        except Exception:
            geometry_error = 'No se pudieron cargar las capas PostGIS. Revisa la conexión, tablas y SRID.'
            logging.warning('PostGIS no disponible; el simulador sigue funcionando.')
    app.extensions['geometry'] = geometry
    store = Path(app.config['STORE_PATH'])
    store.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(store) as db:
        db.execute('''CREATE TABLE IF NOT EXISTS locations (
            device_id TEXT PRIMARY KEY, latitude REAL NOT NULL, longitude REAL NOT NULL,
            status TEXT NOT NULL, trail_name TEXT, distance_meters REAL, is_inside_park INTEGER,
            power_line_distance REAL, accuracy REAL, updated REAL NOT NULL)''')
    require_role=install_access(app,store)
    def auth(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            expected = app.config['API_KEY']
            if not expected:
                return jsonify(error='Configura ECOTRACK_API_KEY para habilitar ubicaciones GPS.'), 503
            supplied = request.headers.get('Authorization', '')
            if not hmac.compare_digest(supplied.encode(), ('Bearer ' + expected).encode()):
                return jsonify(error='Acceso no autorizado.'), 401
            return fn(*args, **kwargs)
        return wrapper
    def records():
        now = time.time()
        with sqlite3.connect(store) as db:
            db.row_factory = sqlite3.Row
            db.execute('DELETE FROM locations WHERE updated < ?', (now-app.config['LOCATION_RETENTION_SECONDS'],))
            rows = db.execute('SELECT * FROM locations ORDER BY updated DESC').fetchall()
        users = []
        for row in rows:
            d = dict(row)
            stale = now-d['updated'] > app.config['LOCATION_EXPIRY_SECONDS']
            users.append({
                'id': d['device_id'], 'display_name': d['device_id'], 'role': 'visitante',
                'latitude': d['latitude'], 'longitude': d['longitude'],
                'status': 'sin_senal' if stale else d['status'], 'last_status': d['status'],
                'trail_name': d['trail_name'], 'distance_meters': d['distance_meters'],
                'is_inside_park': bool(d['is_inside_park']), 'power_line_distance': d['power_line_distance'],
                'accuracy_meters': d['accuracy'], 'stale': stale,
                'last_seen': datetime.fromtimestamp(d['updated'], timezone.utc).isoformat(),
            })
        return users
    @app.get('/')
    def home():
        return send_from_directory(ROOT / 'dist', 'index.html')
    @app.get('/<path:filename>')
    def static_file(filename):
        return send_from_directory(ROOT / 'dist', filename)
    @app.get('/api/health')
    def health():
        return jsonify(status='ok', park=PARK, mode='postgis' if geometry.ready else 'demo',
                       geometry_ready=geometry.ready, missing_layers=geometry.missing,
                       gps_enabled=bool(app.config['API_KEY']) and geometry.ready,
                       geometry_error=geometry_error, version='3.1.0', roles_enabled=True)
    @app.post('/login')
    def login():
        return jsonify(error='El acceso basado solo en username/password_hash fue retirado. Utiliza Authorization: Bearer con ECOTRACK_API_KEY.'), 410
    @app.post('/check')
    @auth
    def check():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify(error='Se requiere un objeto JSON.'), 400
        try:
            if isinstance(data.get('latitude'), bool) or isinstance(data.get('longitude'), bool):
                raise ValueError()
            latitude, longitude = float(data['latitude']), float(data['longitude'])
            if not math.isfinite(latitude) or not math.isfinite(longitude) or not -90<=latitude<=90 or not -180<=longitude<=180:
                raise ValueError()
            device = data.get('device_id')
            if not isinstance(device, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', device):
                raise ValueError()
            accuracy = data.get('accuracy')
            if accuracy is not None:
                if isinstance(accuracy, bool):
                    raise ValueError()
                accuracy = float(accuracy)
                if not math.isfinite(accuracy) or not 0<=accuracy<=100000:
                    raise ValueError()
        except (KeyError, TypeError, ValueError):
            return jsonify(error='Coordenadas, device_id o precisión GPS no válidos.'), 400
        if not geometry.ready:
            return jsonify(error='No hay cartografía del parque cargada. No se guardó ni se clasificó la ubicación.', status='sin_verificar'), 503
        result = geometry.evaluate(latitude, longitude, app.config['TRAIL_THRESHOLD_METERS'], app.config['POWER_LINE_THRESHOLD_METERS'])
        if result['status']=='seguro' and (accuracy is None or accuracy>app.config['TRAIL_THRESHOLD_METERS']):
            result['status']='sin_verificar'
            result['message']='La precisión GPS no permite confirmar que está dentro del sendero.'
        with sqlite3.connect(store) as db:
            db.execute('''INSERT INTO locations VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT(device_id) DO UPDATE SET
                latitude=excluded.latitude, longitude=excluded.longitude, status=excluded.status,
                trail_name=excluded.trail_name, distance_meters=excluded.distance_meters,
                is_inside_park=excluded.is_inside_park, power_line_distance=excluded.power_line_distance,
                accuracy=excluded.accuracy, updated=excluded.updated''',
                (device, latitude, longitude, result['status'], result['trail']['name'], result['trail']['distance_meters'],
                 int(result['park']['inside']), result['powerLine']['distance_meters'], accuracy, time.time()))
        result['accuracy_meters']=accuracy
        return jsonify(result)
    @app.get('/api/map/users')
    @auth
    def map_users():
        return jsonify(users=records(), source='gps', park=PARK)
    @app.get('/users/locations')
    @auth
    def locations():
        exclude = request.headers.get('X-DeviceId')
        return jsonify(users=[u for u in records() if u['id']!=exclude], source='gps')
    @app.get('/api/map/geojson')
    @auth
    def geojson():
        if not geometry.ready:
            return jsonify(error='No hay capas geográficas cargadas.'), 503
        return jsonify(geometry.geojson)
    @app.get('/api/dashboard/stats')
    @auth
    def stats():
        users=records()
        active=[u for u in users if not u['stale']]
        distribution={}
        for u in active:
            name=u['trail_name'] or 'Sin sendero'
            distribution[name]=distribution.get(name,0)+1
        return jsonify(metrics={'visitors':len(active),'guards':0,'admins':0,
                                'at_risk':sum(u['status'] in ('advertencia','peligro','sin_verificar') for u in active),
                                'offline':sum(u['stale'] for u in users),
                                'outside_park':sum(not u['is_inside_park'] for u in active)},
                       trails=[{'name':name,'count':count,'status':'Con visitantes'} for name,count in sorted(distribution.items())],source='gps')
    @app.after_request
    def headers(response):
        response.headers['X-Content-Type-Options']='nosniff'
        response.headers['Referrer-Policy']='same-origin'
        if request.path.startswith('/api/') or request.path in ('/check','/users/locations'):
            response.headers['Cache-Control']='no-store'
        return response
    @app.errorhandler(413)
    def oversized(error):
        return jsonify(error='La solicitud supera el tamaño permitido.'), 413
    @app.errorhandler(500)
    def internal(error):
        return jsonify(error='Error interno. Consulta el registro del servidor.'), 500
    return app

if __name__ == '__main__':
    from waitress import serve
    app=create_app()
    host=os.environ.get('HOST','127.0.0.1')
    port=int(os.environ.get('PORT','5000'))
    print(f'EcoTrack: http://{host}:{port} · Demostración disponible sin base de datos')
    serve(app, host=host, port=port)
