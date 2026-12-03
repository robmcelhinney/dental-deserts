#!/usr/bin/env python3
"""Refresh the council attendance snapshot from NHSBSA's latest release."""
import csv
import hashlib
import io
import json
import re
import tempfile
from pathlib import Path
from urllib.request import urlopen

from build_patients_seen import build

PACKAGE_URL = 'https://opendata.nhsbsa.net/api/3/action/package_show?id=dental-official-statistics'
OUT = Path('data/processed/patients_seen.json')
BOUNDARIES = Path('data/processed/council_boundaries.geojson')
RESOURCE = re.compile(r'^SDC_GEO_DENTAL_PATIENTS_SEEN_PATIENT_LOCATION_(\d+)_(\d+)$', re.I)


def select_resource(package):
    matches = []
    for resource in package['result']['resources']:
        match = RESOURCE.fullmatch(resource['name'])
        if match and resource.get('format', '').lower() == 'csv':
            matches.append((int(match.group(2)), int(match.group(1)), resource['created'], resource))
    if not matches:
        raise ValueError('No NHSBSA patient-location attendance CSV found')
    return max(matches, key=lambda item: item[:3])[3]


def validate(snapshot, previous, boundary_codes):
    if snapshot['date'] < previous['date']:
        raise ValueError('NHSBSA reporting date is older than the current snapshot')
    if set(snapshot['councils']) != boundary_codes:
        raise ValueError('Council coverage changed; update boundaries or review the NHSBSA data')
    for code, council in previous['councils'].items():
        if not {'adult', 'child'}.intersection(council).issubset(snapshot['councils'][code]):
            raise ValueError(f'Attendance data is missing for {code}')


def main():
    previous = json.loads(OUT.read_text())
    with urlopen(PACKAGE_URL, timeout=60) as response:
        resource = select_resource(json.load(response))
    source_hash = resource.get('hash') or ''
    if source_hash and previous.get('source_hash') == source_hash:
        print('NHSBSA attendance file unchanged')
        return
    print('Downloading', resource['name'], flush=True)
    with tempfile.TemporaryFile(mode='w+b') as download:
        digest = hashlib.sha256()
        with urlopen(resource['url'], timeout=120) as response:
            while chunk := response.read(1024 * 1024):
                digest.update(chunk)
                download.write(chunk)
        if re.fullmatch(r'[a-fA-F0-9]{64}', source_hash) and digest.hexdigest() != source_hash.lower():
            raise ValueError('Downloaded NHSBSA file does not match its published hash')
        download.seek(0)
        with io.TextIOWrapper(download, encoding='utf-8-sig', newline='') as source:
            snapshot = build(csv.DictReader(source))
    boundaries = json.loads(BOUNDARIES.read_text())
    codes = {feature['properties']['code'] for feature in boundaries['features']}
    validate(snapshot, previous, codes)
    snapshot['source_hash'] = source_hash
    with tempfile.NamedTemporaryFile(mode='w', dir=OUT.parent, delete=False, encoding='utf-8') as target:
        temporary = Path(target.name)
        try:
            json.dump(snapshot, target, separators=(',', ':'))
            target.write('\n')
        except Exception:
            temporary.unlink(missing_ok=True)
            raise
    temporary.replace(OUT)
    print('Updated NHSBSA attendance to', snapshot['date'])


if __name__ == '__main__':
    main()
