"""Password roles and server-enforced permissions for the local academic demo."""
from datetime import timedelta
from functools import wraps
from pathlib import Path
import hmac
import secrets
import sqlite3
import time
from urllib.parse import urlsplit
from flask import Blueprint, current_app, jsonify, request, session
from werkzeug.security import check_password_hash, generate_password_hash
from backend.simulation import Simulation, DemoError


def install_access(app, database):
    secret_path=Path(database).parent/'session.key'
    if not app.config.get('SECRET_KEY'):
        try:
            with secret_path.open('x',encoding='ascii') as file:
                file.write(secrets.token_hex(32))
            secret_path.chmod(0o600)
        except FileExistsError:
            pass
        app.config['SECRET_KEY']=secret_path.read_text(encoding='ascii').strip()
    app.config.update(SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Lax',
                      PERMANENT_SESSION_LIFETIME=timedelta(hours=8),SESSION_COOKIE_NAME='ecotrack_session')
    with sqlite3.connect(database) as db:
        db.execute('CREATE TABLE IF NOT EXISTS accounts (username TEXT PRIMARY KEY, password_hash TEXT NOT NULL, role TEXT NOT NULL, guard_id TEXT)')
        for name,password,role,guard in (
            ('admin',app.config.get('ADMIN_PASSWORD','EcoAdmin2026!'),'admin',None),
            ('seguridad',app.config.get('GUARD_PASSWORD','EcoGuardia2026!'),'guard','G-01')):
            if not db.execute('SELECT 1 FROM accounts WHERE username=?',(name,)).fetchone():
                db.execute('INSERT INTO accounts VALUES (?,?,?,?)',(name,generate_password_hash(password),role,guard))
    simulation=Simulation(database)
    app.extensions['simulation']=simulation
    attempts={}
    bp=Blueprint('roles',__name__)

    def token():
        if 'csrf' not in session: session['csrf']=secrets.token_urlsafe(32)
        return session['csrf']

    def principal():
        role=session.get('role','guest')
        return {'role':role,'username':session.get('username'), 'guard_id':session.get('guard_id'),
                'display_name':{'admin':'Administrador','guard':'Guardia de seguridad','guest':'Visitante'}[role],
                'csrf_token':token()}

    def required(*roles):
        def decorator(fn):
            @wraps(fn)
            def wrapped(*args,**kwargs):
                role=session.get('role','guest')
                if role not in roles:
                    return jsonify(error='No tienes permiso para esta acción.'),401 if role=='guest' else 403
                return fn(*args,**kwargs)
            return wrapped
        return decorator

    @bp.before_request
    def protect_mutation():
        if request.method in ('POST','PUT','PATCH','DELETE'):
            expected=session.get('csrf','')
            supplied=request.headers.get('X-CSRF-Token','')
            if not expected or not hmac.compare_digest(expected,supplied):
                return jsonify(error='Sesión desactualizada. Recarga la página e inténtalo nuevamente.'),403
            origin=request.headers.get('Origin')
            if origin and urlsplit(origin).netloc != request.host:
                return jsonify(error='Origen de solicitud no permitido.'),403

    @bp.get('/api/auth/session')
    def whoami(): return jsonify(principal())

    @bp.post('/api/auth/login')
    def login():
        data=request.get_json(silent=True)
        if not isinstance(data,dict) or not isinstance(data.get('username'),str) or not isinstance(data.get('password'),str):
            return jsonify(error='Indica usuario y contraseña.'),400
        if len(data['username'])>80 or len(data['password'])>256: return jsonify(error='Credenciales no válidas.'),400
        key=(request.remote_addr,data['username'])
        now=time.monotonic()
        failures=[t for t in attempts.get(key,[]) if now-t<60]
        if len(failures)>=5: return jsonify(error='Demasiados intentos. Espera un minuto antes de volver a intentar.'),429
        with sqlite3.connect(database) as db:
            row=db.execute('SELECT password_hash,role,guard_id FROM accounts WHERE username=?',(data['username'],)).fetchone()
        if row is None or not check_password_hash(row[0],data['password']):
            attempts[key]=failures+[now]
            return jsonify(error='Usuario o contraseña incorrectos.'),401
        attempts.pop(key,None)
        visitor_id,visitor_session=session.get('visitor_id'),session.get('visitor_session')
        session.clear();session.permanent=True
        session.update(role=row[1],username=data['username'],guard_id=row[2],visitor_id=visitor_id,visitor_session=visitor_session)
        return jsonify(principal())

    @bp.post('/api/auth/logout')
    def logout():
        visitor_id,visitor_session=session.get('visitor_id'),session.get('visitor_session')
        session.clear();session.update(visitor_id=visitor_id,visitor_session=visitor_session)
        return jsonify(principal())

    @bp.get('/api/demo/state')
    @required('admin','guard')
    def state(): return jsonify(simulation.read())

    @bp.post('/api/demo/action')
    @required('admin','guard')
    def action():
        data=request.get_json(silent=True)
        if not isinstance(data,dict): return jsonify(error='Se requiere un objeto JSON.'),400
        try:
            result=simulation.command(data.get('operation'),data,session['role'],session.get('guard_id'))
            return jsonify(result)
        except PermissionError as error: return jsonify(error=str(error)),403
        except DemoError as error: return jsonify(error=str(error)),400

    @bp.get('/api/visitor/status')
    def visitor_status():
        own=simulation.own(session.get('visitor_id'),session.get('visitor_session'))
        return jsonify(visitor=own,running=simulation.state['running'],time=simulation.state['time'])

    @bp.post('/api/visitor/join')
    def join():
        data=request.get_json(silent=True)
        if not isinstance(data,dict): return jsonify(error='Selecciona un sendero.'),400
        try:
            visitor_id=simulation.join(data.get('trail'),session.get('visitor_id'),session.get('visitor_session'))
            session['visitor_id']=visitor_id
            session['visitor_session']=simulation.state.get('sessionId','initial')
            return jsonify(visitor=simulation.own(visitor_id,session['visitor_session']))
        except DemoError as error: return jsonify(error=str(error)),400

    app.register_blueprint(bp)
    return required
