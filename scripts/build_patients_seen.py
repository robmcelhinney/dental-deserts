"""Build council totals from the NHSBSA patient-location CSV.

Usage: python3 scripts/build_patients_seen.py downloaded.csv 2026-06-30
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path


def build(rows, date=None):
    groups = defaultdict(list)
    latest = date or ''
    for row in rows:
        if row['GEOGRAPHY_TYPE'] == 'LOCAL_AUTHORITY' and row['GEOGRAPHY_ONS_CODE'].startswith('E'):
            row_date = row['PSEEN_END_DATE']
            if date is None and row_date > latest:
                latest = row_date
                groups.clear()
            if row_date != latest:
                continue
            groups[(row['GEOGRAPHY_ONS_CODE'], row['GEOGRAPHY_NAME'], row['PATIENT_TYPE'])].append(row)
    councils = {}
    for (code, name, kind), records in groups.items():
        expected = {str(n) for n in range(18)} if kind == 'Child' else {'18-64', '65-74', '75-84', '85+'} if kind == 'Adult' else set()
        if not expected or {r['AGE_BAND'] for r in records} != expected or len(records) != len(expected):
            continue
        councils.setdefault(code, {'name': name})
        if any(not r['PATIENTS_SEEN'].isdigit() or not r['POPULATION'].isdigit() for r in records):
            continue
        seen = sum(int(r['PATIENTS_SEEN']) for r in records)
        population = sum(int(r['POPULATION']) for r in records)
        if population:
            councils.setdefault(code, {'name': name})[kind.lower()] = {'seen': seen, 'population': population}
    if not any('adult' in council or 'child' in council for council in councils.values()):
        raise ValueError('No complete local authority records found')
    return {'date': latest, 'councils': councils}


if __name__ == '__main__':
    with open(sys.argv[1], newline='', encoding='utf-8-sig') as source:
        result = build(csv.DictReader(source), sys.argv[2])
    Path('data/processed/patients_seen.json').write_text(json.dumps(result, separators=(',', ':')) + '\n')
