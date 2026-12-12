"""Authoritative demonstration state shared by administrator, guard and visitor views."""
from copy import deepcopy
from pathlib import Path
import json
import math
import re
import sqlite3
import threading
import time
from backend.park import RESTRICTED, point_at, inside, first_entry

CATALOG = json.loads((Path(__file__).parent / 'demo_catalog.json').read_text(encoding='utf-8'))
TRAILS = {t['id']: t for t in CATALOG['trails']}
SCENARIOS = CATALOG['scenarios']
STATUSES = CATALOG['statusLabels']
MAX_VISITORS = 2000

class DemoError(ValueError):
    pass

class Simulation:
    def __init__(self, database, clock=time.monotonic):
        self.database = str(database)
        self.clock = clock
        self.lock = threading.RLock()
        self.last_tick = clock()
        self.last_saved = clock()
        with sqlite3.connect(self.database) as db:
            db.execute('CREATE TABLE IF NOT EXISTS demo_state (id INTEGER PRIMARY KEY CHECK (id=1), payload TEXT NOT NULL, revision INTEGER NOT NULL)')
            row = db.execute('SELECT payload, revision FROM demo_state WHERE id=1').fetchone()
        self.state = self.validate(json.loads(row[0])) if row else deepcopy(CATALOG['seed'])
        self.revision = row[1] if row else 1
        self.state['running'] = False
        self.save()

    def save(self):
        with sqlite3.connect(self.database) as db:
            db.execute('INSERT INTO demo_state VALUES (1,?,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload, revision=excluded.revision',
                       (json.dumps(self.state, ensure_ascii=False, allow_nan=False), self.revision))
        self.last_saved = self.clock()

    def event(self, message, kind='info'):
        s = self.state
        s['events'].insert(0, {'id': f"E-{s['time']}-{len(s['events'])}", 'time': s['time'], 'message': str(message)[:300], 'type': kind})
        s['events'] = s['events'][:150]

    def snapshot(self):
        s = self.state
        active = [v for v in s['visitors'] if v['status'] != 'finished']
        point = {'time': s['time'], 'active': len(active), 'safe': sum(v['status']=='safe' for v in active),
                 'alerts': sum(a['state']!='resolved' for a in s['alerts'])}
        if s['history'] and s['history'][-1]['time'] == s['time']:
            s['history'][-1] = point
        else:
            s['history'].append(point)
        s['history'] = s['history'][-180:]

    def advance(self):
        now = self.clock()
        elapsed = max(0, now-self.last_tick)
        self.last_tick = now
        if not self.state['running'] or not elapsed:
            return
        s = self.state
        # Only simulated time changes. This is not GPS or physical walking speed.
        dt = min(elapsed, 86400) * s['speed']
        s['time'] += dt
        for v in s['visitors']:
            if v['status'] == 'approaching':
                journey = v['zoneJourney']
                previous = v['mapPosition'][:]
                journey['elapsed'] = min(journey['duration'], journey['elapsed'] + dt)
                ratio = journey['elapsed'] / journey['duration']
                v['mapPosition'] = [journey['origin'][i] + (journey['target'][i] - journey['origin'][i]) * ratio for i in (0, 1)]
                v['lastSeen'] = s['time']
                self.check_zone(v, previous)
                continue
            if v['status'] != 'safe':
                continue
            v['progress'] = min(1, v['progress']+v['pace']*dt)
            v['lastSeen'] = s['time']
            if self.check_zone(v):
                continue
            if v['progress'] >= 1:
                v['status'] = 'finished'
                v['finishedAt'] = s['time']
                self.event(f"{v['id']} finalizó su recorrido", 'success')
                self.revision += 1
        if s['time']-s['history'][-1]['time'] >= 30:
            self.snapshot()
        if now-self.last_saved >= 5:
            self.save()

    def read(self):
        with self.lock:
            self.advance()
            return {'state': deepcopy(self.state), 'revision': self.revision}

    def add_visitor(self, trail, progress=0, name=None):
        if trail not in TRAILS:
            raise DemoError('Sendero no válido.')
        if len(self.state['visitors']) >= MAX_VISITORS:
            raise DemoError('La sesión alcanzó 2000 registros. Exporta el reporte y reinicia.')
        s = self.state
        n = s['nextId']; s['nextId'] += 1
        visitor = {'id': f'V-{n:03d}', 'name': name or f'Visitante {n:03d}', 'trail': trail,
                   'progress': progress, 'status':'safe', 'entered':s['time'], 'lastSeen':s['time'],
                   'battery':45+(n*17)%54, 'pace':.00045+(n%5)*.0001, 'offset':[0,0]}
        s['visitors'].append(visitor)
        return visitor

    def trigger(self, scenario, visitor):
        config = SCENARIOS[scenario]
        visitor['status'] = config['status']
        if scenario == 'offtrail': visitor['offset'] = [28,-20]
        s = self.state
        alert = {'id':f"ALT-{s['nextAlert']:03d}", 'visitor':visitor['id'], 'trail':visitor['trail'],
                 'kind':scenario, 'title':config['label'], 'severity':'danger' if scenario in ('sos','restricted') else 'warning',
                 'state':'open', 'time':s['time'], 'assigned':None, 'resolvedAt':None}
        s['nextAlert'] += 1
        s['alerts'].insert(0, alert)
        self.event(f"{alert['title']} · {visitor['id']}", 'alert')
        return alert

    def position(self, visitor):
        if 'mapPosition' in visitor:
            return visitor['mapPosition'][:]
        point = point_at(TRAILS[visitor['trail']]['points'], visitor['progress'])
        return [point[i] + visitor['offset'][i] for i in (0, 1)]

    def check_zone(self, visitor, previous=None):
        if visitor['status'] not in ('safe', 'approaching'):
            return False
        if any(a['visitor'] == visitor['id'] and a['state'] != 'resolved' for a in self.state['alerts']):
            return False
        position = self.position(visitor)
        entry = first_entry(previous, position) if previous is not None else next(((zone, position) for zone in RESTRICTED.values() if inside(position, zone['polygon'])), None)
        if entry is None:
            return False
        zone, position = entry
        visitor.update(zoneId=zone['id'], mapPosition=position)
        visitor.pop('zoneJourney', None)
        alert = self.trigger('restricted', visitor)
        alert.update(zoneId=zone['id'], title='Acceso restringido · ' + zone['name'], detectedPosition=position[:])
        self.event(f"{visitor['id']} cruzó el perímetro de {zone['name']}", 'alert')
        self.revision += 1
        self.snapshot()
        return True

    def launch_restricted(self, data):
        zone_id = data.get('zone')
        if not isinstance(zone_id, str):
            raise DemoError('Selecciona una zona restringida válida.')
        zone = RESTRICTED.get(zone_id)
        if zone is None:
            raise DemoError('Selecciona una zona restringida válida.')
        target_id = data.get('visitor')
        if target_id is not None and not isinstance(target_id, str):
            raise DemoError('Visitante no válido.')
        visitor = next((v for v in self.state['visitors'] if v['id'] == target_id), None) if target_id else None
        if target_id and (visitor is None or visitor['status'] != 'safe' or any(a['visitor'] == target_id and a['state'] != 'resolved' for a in self.state['alerts'])):
            raise DemoError('Selecciona un visitante activo sin incidencias.')
        added = 0
        if visitor is None:
            points = TRAILS[zone['trail']]['points']
            # Start on the closest sampled point of the illustrative trail.
            progress = min((i / 100 for i in range(101)), key=lambda p: math.dist(point_at(points, p), zone['target']))
            visitor = self.add_visitor(zone['trail'], progress)
            added = 1
        origin = self.position(visitor)
        visitor.update(status='approaching', zoneId=zone['id'], mapPosition=origin[:],
                       zoneJourney={'origin':origin, 'target':zone['target'][:], 'duration':18, 'elapsed':0})
        self.state['running'] = True
        self.event(f"{visitor['id']} se aproxima a {zone['name']} (simulación)", 'simulation')
        return {'added':added, 'focusedVisitor':visitor['id']}

    def launch(self, data):
        scenario, trail = data.get('scenario'), data.get('trail')
        if scenario == 'restricted':
            return self.launch_restricted(data)
        count = data.get('count',8)
        if scenario not in SCENARIOS or trail not in TRAILS or type(count) is not int or not 1<=count<=80:
            raise DemoError('Escenario, sendero o cantidad no válidos.')
        current = sum(v['trail']==trail and v['status']!='finished' for v in self.state['visitors'])
        total = max(count, TRAILS[trail]['capacity']+1-current) if scenario=='crowd' else count
        if len(self.state['visitors'])+total > MAX_VISITORS:
            raise DemoError('La sesión excedería 2000 registros.')
        added = [self.add_visitor(trail, i*.009) for i in range(total)]
        if scenario != 'normal': self.trigger(scenario, added[total//2])
        self.state['running'] = True
        self.event(f"{SCENARIOS[scenario]['name']}: {total} visitantes en {TRAILS[trail]['name']}", 'simulation')
        return {'added':total}

    def command(self, operation, data, role, guard_id=None):
        with self.lock:
            if role not in ('admin','guard'):
                raise PermissionError('Inicia sesión como personal autorizado.')
            if operation not in ('assign','resolve') and role != 'admin':
                raise PermissionError('Solo el administrador puede controlar las simulaciones.')
            self.advance()
            result = {}
            s = self.state
            if operation == 'launch': result = self.launch(data)
            elif operation == 'play':
                if type(data.get('running')) is not bool: raise DemoError('Indica un estado de reproducción válido.')
                s['running'] = data['running']
                self.event('Simulación iniciada' if s['running'] else 'Simulación en pausa', 'simulation')
            elif operation == 'speed':
                if type(data.get('speed')) is not int or data['speed'] not in (1,5,20): raise DemoError('Velocidad no válida.')
                s['speed'] = data['speed']
            elif operation == 'settings':
                capacity, speed = data.get('capacity'), data.get('speed')
                if type(capacity) is not int or not 10<=capacity<=5000 or type(speed) is not int or speed not in (1,5,20): raise DemoError('Aforo o velocidad no válidos.')
                s['settings']['capacity'],s['speed'] = capacity,speed
            elif operation == 'reset':
                self.state = deepcopy(CATALOG['seed'])
                self.state['sessionId'] = str(time.time_ns())
            elif operation == 'import':
                self.state = self.validate(data.get('state'))
                self.state['sessionId'] = str(time.time_ns())
            elif operation == 'add-visitor':
                name = data.get('name','')
                if not isinstance(name,str) or not 1<=len(name.strip())<=60: raise DemoError('Usa un nombre ficticio de 1 a 60 caracteres.')
                visitor = self.add_visitor(data.get('trail'),name=name.strip())
                self.event(f"{visitor['id']} ingresó al parque")
            elif operation in ('assign','resolve'):
                alert = next((a for a in s['alerts'] if a['id']==data.get('alert')), None)
                if alert is None or alert['state']=='resolved': raise DemoError('La alerta no existe o ya está resuelta.')
                if operation == 'assign':
                    assigned = data.get('guard')
                    if not any(g['id']==assigned for g in s['guards']): raise DemoError('Guardaparque no válido.')
                    if role=='guard' and (assigned!=guard_id or alert['assigned'] not in (None,guard_id)):
                        raise PermissionError('Solo puedes tomar casos disponibles o asignados a ti.')
                    alert['assigned'],alert['state'] = assigned,'assigned'
                    self.event(f"{assigned} asignado a {alert['id']}")
                else:
                    if role=='guard' and alert['assigned']!=guard_id:
                        raise PermissionError('Toma el caso antes de resolverlo. No puedes resolver casos de otro guardia.')
                    alert['state'],alert['resolvedAt'] = 'resolved',s['time']
                    visitor=next((v for v in s['visitors'] if v['id']==alert['visitor']),None)
                    if alert['kind']=='crowd':
                        active=[v for v in s['visitors'] if v['trail']==alert['trail'] and v['status']!='finished']
                        excess=max(0,len(active)-TRAILS[alert['trail']]['capacity'])
                        removable=[v for v in active if v['id']!=alert['visitor'] and v['status']=='safe'][-excess:] if excess else []
                        for item in removable: item.update(status='finished',finishedAt=s['time'])
                        self.event(f'{len(removable)} visitantes finalizaron durante la atención del aforo', 'success')
                    if visitor and visitor['status']!='finished':
                        visitor.update(status='safe',offset=[0,0],lastSeen=s['time'])
                        for key in ('zoneId','mapPosition','zoneJourney'):
                            visitor.pop(key,None)
                        if alert['kind']=='restricted':
                            self.event(f"{visitor['id']} regresó al sendero tras la atención de seguridad", 'success')
                    self.event(f"{alert['id']} resuelta · {alert['title']}",'success')
            else: raise DemoError('Operación no válida.')
            self.snapshot();self.revision+=1;self.save()
            return {'state':deepcopy(self.state),'revision':self.revision,**result}

    def join(self, trail, previous_id=None, session_id=None):
        with self.lock:
            self.advance()
            own=next((v for v in self.state['visitors'] if v['id']==previous_id and v['status']!='finished'),None)
            if own and session_id==self.state.get('sessionId','initial'): return own['id']
            visitor=self.add_visitor(trail,name='Usuario de demostración')
            self.event(f"{visitor['id']} activó su monitoreo de prueba")
            self.snapshot();self.revision+=1;self.save()
            return visitor['id']

    def own(self, visitor_id, session_id):
        with self.lock:
            self.advance()
            if session_id!=self.state.get('sessionId','initial'): return None
            return deepcopy(next((v for v in self.state['visitors'] if v['id']==visitor_id),None))

    @staticmethod
    def validate(raw):
        def number(v,low=0,high=1e10): return type(v) in (int,float) and math.isfinite(v) and low<=v<=high
        def point(value):
            return isinstance(value,list) and len(value)==2 and number(value[0],60,740) and number(value[1],0,570)
        try:
            s=deepcopy(raw)
            if not isinstance(s,dict) or s.get('version')!=2 or not number(s.get('time')): raise ValueError()
            if any(type(s.get(k)) is not int or not 1<=s[k]<=100000000 for k in ('nextId','nextAlert')): raise ValueError()
            for key,limit in [('visitors',MAX_VISITORS),('alerts',2000),('events',150),('history',180)]:
                if not isinstance(s.get(key),list) or len(s[key])>limit: raise ValueError()
            if not s['history'] or not number(s['settings']['capacity'],10,5000): raise ValueError()
            ids=set()
            for v in s['visitors']:
                if not re.fullmatch(r'V-\d{3,8}',v['id']) or v['id'] in ids or int(v['id'][2:])>=s['nextId']: raise ValueError()
                if v['trail'] not in TRAILS or v['status'] not in STATUSES or not isinstance(v['name'],str) or len(v['name'])>60: raise ValueError()
                if not number(v['progress'],0,1) or not number(v['pace'],0,.01) or not number(v['battery'],0,100): raise ValueError()
                if not all(number(v[k],0,s['time']) for k in ('entered','lastSeen')): raise ValueError()
                if len(v['offset'])!=2 or not all(number(n,-1000,1000) for n in v['offset']): raise ValueError()
                if v['status']=='finished' and not number(v['finishedAt'],0,s['time']): raise ValueError()
                if v['status'] in ('approaching','restricted'):
                    if v.get('zoneId') not in RESTRICTED or not point(v.get('mapPosition')): raise ValueError()
                elif any(key in v for key in ('zoneId','mapPosition','zoneJourney')):
                    raise ValueError()
                if v['status']=='approaching':
                    journey=v.get('zoneJourney',{})
                    if not point(journey.get('origin')) or journey.get('target')!=RESTRICTED[v['zoneId']]['target'] or journey.get('duration')!=18 or not number(journey.get('elapsed'),0,18): raise ValueError()
                    ratio=journey['elapsed']/18
                    expected=[journey['origin'][i]+(journey['target'][i]-journey['origin'][i])*ratio for i in (0,1)]
                    if math.dist(expected,v['mapPosition'])>1e-6: raise ValueError()
                elif 'zoneJourney' in v: raise ValueError()
                ids.add(v['id'])
            alert_ids=set()
            for a in s['alerts']:
                if not re.fullmatch(r'ALT-\d{3,8}',a['id']) or a['id'] in alert_ids or int(a['id'][4:])>=s['nextAlert']: raise ValueError()
                if a['visitor'] not in ids or a['trail'] not in TRAILS or a['kind'] not in SCENARIOS or a['state'] not in ('open','assigned','resolved'): raise ValueError()
                if a['assigned'] not in (None,'G-01','G-02','G-03') or a['severity'] not in ('warning','danger'): raise ValueError()
                if not isinstance(a['title'],str) or len(a['title'])>100 or not number(a['time'],0,s['time']): raise ValueError()
                if a['resolvedAt'] is not None and not number(a['resolvedAt'],0,s['time']): raise ValueError()
                if a['kind']=='restricted':
                    if a.get('zoneId') not in RESTRICTED or not point(a.get('detectedPosition')) or not inside(a['detectedPosition'],RESTRICTED[a['zoneId']]['polygon']): raise ValueError()
                alert_ids.add(a['id'])
            for v in s['visitors']:
                if v['status']=='restricted' and not any(a['kind']=='restricted' and a['visitor']==v['id'] and a['zoneId']==v['zoneId'] and a['state']!='resolved' for a in s['alerts']): raise ValueError()
            for e in s['events']:
                if not number(e['time'],0,s['time']) or not isinstance(e['message'],str) or len(e['message'])>300 or e['type'] not in ('info','system','alert','success','simulation'): raise ValueError()
            for p in s['history']:
                if not number(p['time'],0,s['time']) or not all(number(p[k]) for k in ('active','safe','alerts')): raise ValueError()
            s['guards']=deepcopy(CATALOG['seed']['guards'])
            s['speed']=s.get('speed') if s.get('speed') in (1,5,20) else 1
            s['running']=False;s['selectedTrail']='all'
            return s
        except (ValueError,TypeError,KeyError,AttributeError):
            raise DemoError('El archivo no es una sesión válida de EcoTrack.') from None
