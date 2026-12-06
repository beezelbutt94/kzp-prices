import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile


HEADER = 'Населено място,Търговски обект,Наименование на продукта,Код на продукта,Категория,Цена на дребно,Цена в промоция\n'
LIDL = HEADER + (
    '00123,101 - Тестово/ул. Примерна 1,Овесени ядки 500 г,0007,20,"2,49","1,99"\n'
    '00123,101 - Тестово/ул. Примерна 1,Ориз 1 кг,0008,20,3.10,3.10\n'
    '00123,101 - Тестово/ул. Примерна 1,Счупена цена,0009,20,-9.50,\n'
    '00123,101 - Тестово/ул. Примерна 1,Друга валута,0010,20,8 BGN,\n'
)
METRO = HEADER + '00123,102 - Тестово/ул. Примерна 2,Боб 1 кг,0023,20,4.50,0\n'
ROOT = Path(__file__).resolve().parents[1]


class ParserCLI(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.archive = Path(folder.name) / 'input.zip'

    def write_zip(self, members):
        with zipfile.ZipFile(self.archive, 'w') as archive:
            for filename, csv_text in members.items():
                archive.writestr(filename, csv_text.encode('utf-8-sig'))

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, '-m', 'kzp_prices', str(self.archive), '--date', '2026-12-01', *args],
            cwd=ROOT, text=True, capture_output=True,
        )

    def test_archive_to_utf8_json_lines(self):
        self.write_zip({'feeds/ЛИДЛ.csv': LIDL, 'МЕТРО.csv': METRO, 'ЛИДЛ.txt': 'not CSV', 'Аптека.csv': 'ignored'})
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Овесени ядки', result.stdout)
        first, second, third = map(json.loads, io.StringIO(result.stdout))
        self.assertEqual(first, {
            'snapshot_date': '2026-12-01', 'chain': 'lidl', 'product_code': '0007',
            'name': 'Овесени ядки 500 г', 'price_eur': '2.49', 'promo_price_eur': '1.99',
            'store_external_id': '101', 'store_name': 'Тестово/ул. Примерна 1',
            'store_address': 'ул. Примерна 1', 'ekatte': '00123',
        })
        self.assertIsNone(second['promo_price_eur'])
        self.assertIsNone(third['promo_price_eur'])

    def test_malformed_row_is_reported_without_losing_next_row(self):
        malformed = '00123,"101 - Тестово","Овес;" с плодове",0007,20,2.49,\n'
        self.write_zip({'Lidl.csv': HEADER + malformed + LIDL.splitlines(keepends=True)[1]})
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['product_code'], '0007')
        self.assertIn('Lidl.csv', result.stderr)
        self.assertIn('skipped 1 malformed CSV row', result.stderr)

    def test_filters_selected_chain(self):
        self.write_zip({'Лидл.csv': LIDL, 'Метро.csv': METRO})
        result = self.run_cli('--chain', 'metro')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([json.loads(line)['chain'] for line in result.stdout.splitlines()], ['metro'])

    def test_bad_zip_does_not_emit_rows(self):
        self.archive.write_text('not a zip')
        result = self.run_cli()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, '')
        self.assertIn('zip', result.stderr.lower())

    def test_reports_unsupported_archive(self):
        self.write_zip({'Аптека.csv': 'ignored'})
        result = self.run_cli()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('no matching retailer CSVs', result.stderr)

    def test_bad_header_names_the_member(self):
        self.write_zip({'Lidl.csv': 'different,format\n'})
        result = self.run_cli()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Lidl.csv', result.stderr)
        self.assertNotIn('Traceback', result.stderr)


if __name__ == '__main__':
    unittest.main()
