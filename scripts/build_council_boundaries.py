"""Extract English council boundaries from the ONS May 2026 BGC GeoJSON.

Usage: python3 scripts/build_council_boundaries.py downloaded.geojson
"""
import json
import sys
from pathlib import Path


def rounded(value):
    if isinstance(value, list):
        return [rounded(item) for item in value]
    return round(value, 5)


with open(sys.argv[1], encoding='utf-8') as source:
    data = json.load(source)
if data.get('crs', {}).get('properties', {}).get('name') != 'EPSG:4326':
    raise ValueError('Expected ONS GeoJSON in EPSG:4326 coordinates')
features = []
for feature in data['features']:
    code = feature['properties']['LAD26CD']
    if code.startswith('E'):
        geometry = feature['geometry']
        features.append({'type': 'Feature', 'properties': {'code': code},
                         'geometry': {'type': geometry['type'], 'coordinates': rounded(geometry['coordinates'])}})
if len(features) != 296:
    raise ValueError('Unexpected number of English council boundaries')
Path('data/processed/council_boundaries.geojson').write_text(
    json.dumps({'type': 'FeatureCollection', 'features': features}, separators=(',', ':')) + '\n'
)
