"""Offline-safe unit tests for built-in Data Analysis engine tools."""

from __future__ import annotations

import asyncio
import json
import tempfile
import unittest
from pathlib import Path

from engine.safety import RiskLevel, SentinelPolicy
from engine.tools import ToolRegistry
from engine.tools.data_tools import (
    analyze_dataset,
    build_dashboard_html,
    clean_and_export_dataset,
    load_dataset,
    profile_dataset,
    register_data_tools,
)


class TestDataTools(unittest.TestCase):
    def test_profile_and_analyze_csv_and_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            csv_path = root / "sales.csv"
            csv_path.write_text(
                "City,Category,Revenue\n"
                "Accra,School,1200\n"
                "Accra,School,1200\n"
                "Accra,Clinic,800\n"
                "Kumasi,School,1500\n"
                "Kumasi,Church,\n",
                encoding="utf-8",
            )
            headers, rows = load_dataset(csv_path)
            prof = profile_dataset(headers, rows)
            self.assertEqual(prof["row_count"], 5)
            self.assertEqual(prof["column_count"], 3)
            self.assertEqual(prof["duplicate_rows"], 1)
            self.assertEqual(prof["total_missing_cells"], 1)
            rev_col = next(c for c in prof["columns"] if c["name"] == "Revenue")
            self.assertEqual(rev_col["type"], "numeric")
            self.assertEqual(rev_col["stats"]["sum"], 4700.0)
            self.assertEqual(rev_col["stats"]["mean"], 1175.0)
            self.assertEqual(rev_col["stats"]["median"], 1200.0)

            grp = analyze_dataset(headers, rows, group_by="City", value_column="Revenue", agg="sum")
            self.assertTrue(grp["ok"])
            self.assertEqual(grp["groups"][0]["group"], "Accra")
            self.assertEqual(grp["groups"][0]["sum"], 3200.0)

            flt = analyze_dataset(headers, rows, filter_column="Category", filter_contains="school")
            self.assertEqual(flt["filtered_rows"], 3)

            json_path = root / "leads.json"
            json_path.write_text(
                json.dumps({"results": [{"name": "A", "city": "Accra"}, {"name": "B", "city": "Tema"}]}),
                encoding="utf-8",
            )
            jh, jr = load_dataset(json_path)
            self.assertEqual(jh, ["name", "city"])
            self.assertEqual(len(jr), 2)

    def test_clean_export_csv_and_xlsx_roundtrip_and_traversal_block(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "workspace"
            ws.mkdir()
            headers = ["Name", "City", "Fee"]
            rows = [
                {"Name": "  Nova Hill  ", "City": "Accra", "Fee": "100"},
                {"Name": "Nova Hill", "City": "Accra", "Fee": "100"},
                {"Name": "  ", "City": "", "Fee": ""},
                {"Name": "Golden Bridge", "City": "Cape Coast", "Fee": "250"},
            ]
            csv_out = ws / "clean.csv"
            res_csv = clean_and_export_dataset(headers, rows, csv_out)
            self.assertTrue(res_csv["ok"])
            self.assertEqual(res_csv["rows_before"], 4)
            self.assertEqual(res_csv["empty_rows_removed"], 1)
            self.assertEqual(res_csv["duplicates_removed"], 1)
            self.assertEqual(res_csv["rows_after"], 2)

            xlsx_out = ws / "clean.xlsx"
            res_xlsx = clean_and_export_dataset(headers, rows, xlsx_out)
            self.assertTrue(res_xlsx["ok"])
            self.assertTrue(xlsx_out.is_file())
            xh, xr = load_dataset(xlsx_out)
            self.assertEqual(xh, headers)
            self.assertEqual(len(xr), 2)
            self.assertEqual(xr[0]["Name"], "Nova Hill")

            # Verify tool rejects path traversal outside workspace
            src_csv = ws / "src.csv"
            src_csv.write_text("Name,City\nTest,Accra\n", encoding="utf-8")
            reg = ToolRegistry()
            register_data_tools(reg, workspace_getter=lambda: ws, repo_root=root)
            clean_tool = reg.get("data.clean_export")
            assert clean_tool is not None
            bad = json.loads(asyncio.run(clean_tool.handler({"path": str(src_csv), "output_path": "../escape.csv"})))
            self.assertFalse(bad["ok"])
            self.assertIn("active workspace", bad["error"])

    def test_dashboard_html_escapes_xss_and_sentinel(self) -> None:
        headers = ["Name", "City", "Amount"]
        rows = [
            {"Name": "<script>alert(1)</script>", "City": "Accra", "Amount": "500"},
            {"Name": "Beta", "City": "Kumasi", "Amount": "300"},
        ]
        html_doc = build_dashboard_html("Test <Report>", "sample.csv", headers, rows)
        self.assertIn("<svg", html_doc)
        self.assertIn("Total Rows", html_doc)
        self.assertNotIn("<script>alert(1)</script>", html_doc)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html_doc)

        with tempfile.TemporaryDirectory() as tmp:
            reg = ToolRegistry()
            register_data_tools(reg, workspace_getter=lambda: Path(tmp), repo_root=Path(tmp))
            sentinel = SentinelPolicy(Path(tmp))
            for name in ("data.profile", "data.analyze", "data.clean_export", "data.dashboard"):
                self.assertIsNotNone(reg.get(name))
                v = sentinel.evaluate(name, {"path": "x.csv"})
                self.assertEqual(v.risk, RiskLevel.LOW)
                self.assertFalse(v.requires_approval)


if __name__ == "__main__":
    unittest.main()
