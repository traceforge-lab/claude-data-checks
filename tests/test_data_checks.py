from decimal import Decimal
import json
from pathlib import Path
import tempfile
import unittest

from openpyxl import Workbook

from traceforge_data_checks.import_preview import preview
from traceforge_data_checks.sheet_contract import check


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class ImportPreviewTests(unittest.TestCase):
    def test_documented_example(self):
        result = preview(EXAMPLES / "baseline.csv", EXAMPLES / "incoming.csv",
                         "sku", date_columns=["received"])
        self.assertEqual(result["summary"], {
            "baseline_rows": 3, "incoming_rows": 6, "new": 1, "changed": 1,
            "unchanged": 1, "blocked": 3, "issues": 2,
        })
        self.assertEqual(result["changed"][0]["changes"]["price"],
                         {"before": "12.00", "after": "12.50"})

    def test_destination_collisions_and_multiline_records(self):
        with tempfile.TemporaryDirectory() as directory:
            baseline = Path(directory) / "old.csv"
            incoming = Path(directory) / "new.csv"
            baseline.write_text("id,text\n1,a\n1,b\n", encoding="utf-8")
            incoming.write_text('id,text\n1,"x\ny"\n,z\n', encoding="utf-8-sig")
            result = preview(baseline, incoming, "id")
        self.assertEqual(result["blocked"], [
            {"line": 2, "key": "1", "reasons": ["duplicate_key"]},
            {"line": 4, "key": "", "reasons": ["blank_key"]},
        ])
        self.assertEqual(result["issues"][0]["lines"], [2, 3])


class SheetContractTests(unittest.TestCase):
    def run_contract(self, entries, contract):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "inventory.xlsx"
            book = Workbook()
            book.active.title = "Inventory"
            for row in entries:
                book.active.append(row)
            book.save(path)
            original = path.read_bytes()
            result = check(path, contract)
            self.assertEqual(path.read_bytes(), original)
            return result

    def test_failures_point_to_cells(self):
        contract = json.loads((EXAMPLES / "inventory.json").read_text(encoding="utf-8"))
        result = self.run_contract(
            [("SKU", "Quantity"), ("A01", 8), ("A01", -3), ("C05", 5), ("Total", 99)],
            contract,
        )
        self.assertEqual([item["cell"] for item in result["failures"]], ["A3", "B3", "B5"])
        self.assertEqual(result["failures"][0]["first_cell"], "A2")

    def test_decimal_sum_and_missing_formula_cache(self):
        rule = {"type": "sum_equals", "range": "B1:B2", "total": "B3", "tolerance": Decimal("0.0")}
        contract = {"sheet": "Inventory", "rules": [rule]}
        result = self.run_contract([(None, 0.1), (None, 0.2), (None, 0.3)], contract)
        self.assertTrue(result["passed"])
        result = self.run_contract([(None, 0.1), (None, 0.2), (None, "=SUM(B1:B2)")], contract)
        self.assertEqual(result["failures"][0]["cell"], "B3")

    def test_empty_cells_past_last_row_are_reported(self):
        contract = {"sheet": "Inventory", "rules": [{"type": "unique", "range": "A2:A4"}]}
        result = self.run_contract([("Header",), ("ABC",)], contract)
        self.assertEqual([item["cell"] for item in result["failures"]], ["A3", "A4"])
