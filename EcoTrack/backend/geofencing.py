"""Geofencing with explicit coverage: never classify unknown geography as safe."""
from dataclasses import dataclass, field
import json
from shapely.geometry import Point, shape, mapping
from shapely import transform as transform_geometry
from shapely.ops import unary_union
from pyproj import Transformer

TO_METERS = Transformer.from_crs(4326, 32617, always_xy=True).transform
def project(geometry):
    return transform_geometry(geometry, TO_METERS, interleaved=False)

REQUIRED_LAYERS = ('park', 'research', 'plume', 'power_lines')

@dataclass
class GeometrySet:
    trails: list = field(default_factory=list)
    layers: dict = field(default_factory=dict)
    geojson: dict = field(default_factory=lambda: {'type': 'FeatureCollection', 'features': []})

    @property
    def ready(self):
        return bool(self.trails) and self.layers.get('park') is not None

    @property
    def missing(self):
        return [k for k in REQUIRED_LAYERS if self.layers.get(k) is None]

    def evaluate(self, latitude, longitude, trail_threshold=15, power_threshold=30):
        if not self.ready:
            raise ValueError('No hay cartografía suficiente para evaluar una ubicación.')
        point = project(Point(longitude, latitude))
        name, trail = min(self.trails, key=lambda item: point.distance(item[1]))
        distance = point.distance(trail)
        details = {}
        for key in REQUIRED_LAYERS:
            geometry = self.layers.get(key)
            details[key] = {'distance_meters': round(point.distance(geometry), 2) if geometry is not None else None,
                            'inside': geometry.covers(point) if geometry is not None else None}
        status, message = 'seguro', 'Dentro del sendero según las capas configuradas.'
        if self.missing:
            status, message = 'sin_verificar', 'Cobertura parcial: faltan capas de riesgo para confirmar seguridad.'
        if distance > trail_threshold:
            status, message = 'advertencia', 'Fuera del sendero.'
        if details['plume']['inside']:
            status, message = 'advertencia', 'Dentro de la zona de la grúa.'
        if details['research']['inside']:
            status, message = 'advertencia', 'Dentro de una zona de investigación.'
        if details['park']['inside'] is False:
            status, message = 'advertencia', 'Fuera del parque.'
        power_distance = details['power_lines']['distance_meters']
        if power_distance is not None and power_distance < power_threshold:
            status, message = 'peligro', 'Cerca de una línea de alta tensión.'
        return {'status': status, 'message': message,
                'location': {'latitude': latitude, 'longitude': longitude},
                'trail': {'name': name, 'distance_meters': round(distance, 2)},
                'powerLine': {'distance_meters': power_distance},
                'park': details['park'], 'researchZone': details['research'], 'plume': details['plume'],
                'coverage': {'complete': not self.missing, 'missing_layers': self.missing},
                'source': 'postgis'}


def load_postgis(database_url):
    """Read existing tables; never create, alter or migrate the user's database."""
    import psycopg2
    from psycopg2 import sql
    result = GeometrySet()
    tables = {'park': 'limites_pnm', 'research': 'parcela_1ha_pnm',
              'plume': 'pluma_grua_pnm', 'power_lines': 'lineas_tension'}
    with psycopg2.connect(database_url, connect_timeout=5) as connection:
        connection.set_session(readonly=True, autocommit=True)
        with connection.cursor() as cursor:
            cursor.execute('SET statement_timeout = 10000')
            cursor.execute("SELECT nombre, ST_AsGeoJSON(ST_Transform(geom,4326)) FROM senderos WHERE tipo = ANY(%s) AND geom IS NOT NULL", (['Sendero Actual', 'Sendero', 'Carretera'],))
            for name, raw in cursor.fetchall():
                geo = json.loads(raw)
                geometry = shape(geo)
                if geometry.is_empty or not geometry.is_valid:
                    continue
                result.trails.append((name or 'Sendero sin nombre', project(geometry)))
                result.geojson['features'].append({'type': 'Feature', 'geometry': geo, 'properties': {'name': name, 'layer': 'trail'}})
            for layer, table in tables.items():
                cursor.execute('SELECT to_regclass(%s)', (table,))
                if cursor.fetchone()[0] is None:
                    continue
                cursor.execute(sql.SQL('SELECT ST_AsGeoJSON(ST_Transform(geom,4326)) FROM {} WHERE geom IS NOT NULL').format(sql.Identifier(table)))
                geometries = []
                for (raw,) in cursor.fetchall():
                    geo = json.loads(raw)
                    geometry = shape(geo)
                    if geometry.is_empty or not geometry.is_valid:
                        continue
                    geometries.append(project(geometry))
                    result.geojson['features'].append({'type': 'Feature', 'geometry': geo, 'properties': {'name': table, 'layer': layer}})
                if geometries:
                    result.layers[layer] = unary_union(geometries)
    return result
