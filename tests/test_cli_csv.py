import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from kzp_prices import _EXPECTED_COLUMNS


class CsvCliTest(unittest.TestCase):
    def test_csv_round_trips_and_jsonl_stays_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "fixture.zip"
            rows = io.StringIO(newline="")
            writer = csv.writer(rows)
            writer.writerow(_EXPECTED_COLUMNS)
            writer.writerow(["00001", "123 - София", 'Кисело мляко, "Домашно"', "0007", "храни", "2,49", ""])
            writer.writerow(["00002", "321 - София", "Сирене", "0008", "храни", "4.00", "3.00"])
            with zipfile.ZipFile(archive, "w") as zipped:
                zipped.writestr("lidl.csv", rows.getvalue())
            command = [sys.executable, "-m", "kzp_prices", str(archive), "--date", "2026-12-06"]
            options = {"check": True, "capture_output": True, "encoding": "utf-8"}
            default = subprocess.run(command, **options)
            explicit_jsonl = subprocess.run(command + ["--format", "jsonl"], **options)
            csv_result = subprocess.run(command + ["--format", "csv"], **options)
        self.assertEqual(default.stdout, explicit_jsonl.stdout)
        self.assertEqual((default.stderr, explicit_jsonl.stderr, csv_result.stderr), ("", "", ""))
        parsed = csv.DictReader(io.StringIO(csv_result.stdout))
        self.assertEqual(
            parsed.fieldnames,
            ["snapshot_date", "chain", "product_code", "name", "price_eur",
             "promo_price_eur", "store_external_id", "store_name", "store_address", "ekatte"],
        )
        actual = list(parsed)
        expected = [
            {key: "" if value is None else value for key, value in json.loads(line).items()}
            for line in default.stdout.splitlines()
        ]
        self.assertEqual(actual, expected)
        self.assertEqual(len(actual), 2)
        self.assertEqual(actual[0]["name"], 'Кисело мляко, "Домашно"')
        self.assertEqual(actual[0]["product_code"], "0007")
        self.assertEqual(actual[0]["price_eur"], "2.49")
        self.assertEqual(actual[0]["promo_price_eur"], "")
