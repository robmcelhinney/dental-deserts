import unittest
import sys
import csv
import io
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from scripts.build_patients_seen import build
from fetch_patients_seen import select_resource, validate
import fetch_patients_seen


class PatientsSeenTest(unittest.TestCase):
    def test_totals_and_suppression(self):
        rows = [
            {'PSEEN_END_DATE': '2026-06-30', 'GEOGRAPHY_TYPE': 'LOCAL_AUTHORITY',
             'GEOGRAPHY_ONS_CODE': 'E09000022', 'GEOGRAPHY_NAME': 'Lambeth',
             'PATIENT_TYPE': 'Adult', 'AGE_BAND': age, 'PATIENTS_SEEN': '10', 'POPULATION': '20'}
            for age in ('18-64', '65-74', '75-84', '85+')
        ]
        self.assertEqual(build(rows, '2026-06-30')['councils']['E09000022']['adult'],
                         {'seen': 40, 'population': 80})
        rows[0]['PATIENTS_SEEN'] = '*'
        with self.assertRaises(ValueError):
            build(rows, '2026-06-30')

    def test_latest_date_and_validation(self):
        def records(date, seen):
            return [{'PSEEN_END_DATE': date, 'GEOGRAPHY_TYPE': 'LOCAL_AUTHORITY',
                     'GEOGRAPHY_ONS_CODE': 'E09000022', 'GEOGRAPHY_NAME': 'Lambeth',
                     'PATIENT_TYPE': 'Adult', 'AGE_BAND': age, 'PATIENTS_SEEN': seen, 'POPULATION': '20'}
                    for age in ('18-64', '65-74', '75-84', '85+')]
        snapshot = build(records('2026-06-30', '10') + records('2026-09-30', '11') + records('2026-06-30', '10'))
        self.assertEqual(snapshot['date'], '2026-09-30')
        self.assertEqual(snapshot['councils']['E09000022']['adult']['seen'], 44)
        validate(snapshot, snapshot, {'E09000022'})
        suppressed = {'date': snapshot['date'], 'councils': {'E09000022': {'name': 'Lambeth'}}}
        validate(suppressed, snapshot, {'E09000022'})
        with self.assertRaises(ValueError):
            validate(snapshot, {'date': '2026-12-31', 'councils': {}}, {'E09000022'})
        with self.assertRaises(ValueError):
            validate(snapshot, snapshot, {'E09000023'})

    def test_selects_latest_patient_location_resource(self):
        def resource(name):
            return {'name': name, 'format': 'CSV', 'created': '2026-01-01'}
        old = resource('SDC_GEO_DENTAL_PATIENTS_SEEN_PATIENT_LOCATION_201920_202526')
        new = resource('SDC_GEO_DENTAL_PATIENTS_SEEN_PATIENT_LOCATION_201920_202627')
        imd = resource('SDC_GEO_DENTAL_IMD_PATIENTS_SEEN_PATIENT_LOCATION_201920_202728')
        self.assertEqual(select_resource({'result': {'resources': [old, imd, new]}}), new)

    def test_refresh_downloads_and_replaces_snapshot(self):
        rows = [{'PSEEN_END_DATE': '2026-09-30', 'GEOGRAPHY_TYPE': 'LOCAL_AUTHORITY',
                 'GEOGRAPHY_ONS_CODE': 'E09000022', 'GEOGRAPHY_NAME': 'Lambeth',
                 'PATIENT_TYPE': 'Adult', 'AGE_BAND': age, 'PATIENTS_SEEN': '10', 'POPULATION': '20'}
                for age in ('18-64', '65-74', '75-84', '85+')]
        contents = io.StringIO(newline='')
        writer = csv.DictWriter(contents, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
        resource = {'name': 'SDC_GEO_DENTAL_PATIENTS_SEEN_PATIENT_LOCATION_201920_202627',
                    'format': 'CSV', 'created': '2026-10-01', 'url': 'https://example.test/file', 'hash': ''}
        metadata = json.dumps({'result': {'resources': [resource]}}).encode()
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'patients_seen.json'
            boundaries = Path(directory) / 'boundaries.json'
            output.write_text(json.dumps({'date': '2026-06-30', 'councils': {'E09000022': {'adult': {}}}}))
            boundaries.write_text(json.dumps({'features': [{'properties': {'code': 'E09000022'}}]}))
            with patch.object(fetch_patients_seen, 'OUT', output), patch.object(fetch_patients_seen, 'BOUNDARIES', boundaries), patch.object(fetch_patients_seen, 'urlopen', side_effect=[io.BytesIO(metadata), io.BytesIO(contents.getvalue().encode())]):
                fetch_patients_seen.main()
            self.assertEqual(json.loads(output.read_text())['date'], '2026-09-30')


if __name__ == '__main__':
    unittest.main()
