"""Geofences in the demonstration SVG plane. These are NOT geographic boundaries."""
from pathlib import Path
import json
import math

PARK = json.loads((Path(__file__).parents[1] / 'dist' / 'park.json').read_text(encoding='utf-8'))
ZONES = {zone['id']: zone for zone in PARK['zones']}
RESTRICTED = {key: zone for key, zone in ZONES.items() if zone['restricted']}


def point_at(points, progress):
    lengths = [math.dist(a, b) for a, b in zip(points, points[1:])]
    remaining = max(0, min(1, progress)) * sum(lengths)
    for index, length in enumerate(lengths):
        if remaining <= length or index == len(lengths) - 1:
            ratio = remaining / length if length else 0
            return [points[index][axis] + (points[index + 1][axis] - points[index][axis]) * ratio for axis in (0, 1)]
        remaining -= length


def inside(point, polygon):
    """Ray casting, counting the perimeter as restricted too."""
    x, y = point
    result = False
    for a, b in zip(polygon, polygon[1:] + polygon[:1]):
        cross = (x - a[0]) * (b[1] - a[1]) - (y - a[1]) * (b[0] - a[0])
        if abs(cross) < 1e-8 and min(a[0], b[0]) - 1e-8 <= x <= max(a[0], b[0]) + 1e-8 and min(a[1], b[1]) - 1e-8 <= y <= max(a[1], b[1]) + 1e-8:
            return True
        if (a[1] > y) != (b[1] > y) and x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]:
            result = not result
    return result


def first_entry(start, end):
    """First restricted boundary crossed by a straight movement, even at 20x."""
    def cross(a, b):
        return a[0] * b[1] - a[1] * b[0]
    direction = [end[i] - start[i] for i in (0, 1)]
    hits = []
    for zone in RESTRICTED.values():
        if inside(start, zone['polygon']):
            hits.append((0.0, zone))
            continue
        polygon = zone['polygon']
        for a, b in zip(polygon, polygon[1:] + polygon[:1]):
            edge = [b[i] - a[i] for i in (0, 1)]
            delta = [a[i] - start[i] for i in (0, 1)]
            determinant = cross(direction, edge)
            if abs(determinant) < 1e-10:
                continue
            t, u = cross(delta, edge) / determinant, cross(delta, direction) / determinant
            if 0 <= t <= 1 and 0 <= u <= 1:
                hits.append((t, zone))
        if inside(end, polygon):
            hits.append((1.0, zone))
    if not hits:
        return None
    fraction, zone = min(hits, key=lambda hit: hit[0])
    point = [start[i] + direction[i] * min(1, fraction + 1e-6) for i in (0, 1)]
    return zone, point
