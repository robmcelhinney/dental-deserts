import unittest

from scripts.build_patients_seen import build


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


if __name__ == '__main__':
    unittest.main()
