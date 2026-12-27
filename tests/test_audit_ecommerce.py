#!/usr/bin/env python3
"""Unit tests for ecommerce-roas-guard (YouraLabs, MIT License)."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_DIR / "scripts"
ASSETS_DIR = SKILL_DIR / "assets"
sys.path.insert(0, str(SCRIPTS_DIR))

import audit_ecommerce as mod  # noqa: E402


class TestAuditEcommerce(unittest.TestCase):
    def test_exact_math_with_refunds(self) -> None:
        m = mod.compute_metrics(
            revenue=1000.0,
            refunds=100.0,
            cogs=300.0,
            shipping=50.0,
            fees=50.0,
            ad_spend=250.0,
            orders=10.0,
            inventory_units=300.0,
            daily_velocity=10.0,
        )
        self.assertEqual(m["net_revenue"], 900.0)
        self.assertEqual(m["refund_rate_pct"], 10.0)
        self.assertEqual(m["variable_costs"], 400.0)
        self.assertEqual(m["contribution_margin"], 500.0)
        self.assertAlmostEqual(m["contribution_margin_pct"], 55.56, places=2)
        self.assertEqual(m["post_ad_profit"], 250.0)
        self.assertEqual(m["blended_mer"], 3.6)
        self.assertEqual(m["roas"], 4.0)
        self.assertEqual(m["poas"], 2.0)
        self.assertEqual(m["break_even_roas"], 2.0)
        self.assertEqual(m["aov"], 90.0)
        self.assertEqual(m["cac"], 25.0)
        self.assertEqual(m["days_of_cover"], 30.0)

    def test_zero_division_edge_cases(self) -> None:
        m = mod.compute_metrics(
            revenue=0.0,
            refunds=0.0,
            cogs=0.0,
            shipping=0.0,
            fees=0.0,
            ad_spend=0.0,
            orders=0.0,
            inventory_units=0.0,
            daily_velocity=0.0,
        )
        for key in (
            "refund_rate_pct",
            "contribution_margin_pct",
            "blended_mer",
            "roas",
            "poas",
            "break_even_roas",
            "aov",
            "cac",
            "days_of_cover",
        ):
            self.assertIsNone(m[key], f"Expected None for {key}")

    def test_healthy_baseline_scores_100(self) -> None:
        rows, _ = mod.load_rows(ASSETS_DIR / "sample_healthy_ecommerce.json")
        report = mod.audit_data(rows, source_name="sample_healthy_ecommerce.json")
        self.assertEqual(report["health_score"], 100)
        self.assertEqual(report["flags"], [])
        self.assertEqual(report["currency"], "USD")
        self.assertEqual(report["row_count"], 3)

    def test_sample_csv_triggers_all_flags(self) -> None:
        rows, _ = mod.load_rows(ASSETS_DIR / "sample_ecommerce.csv")
        report = mod.audit_data(rows, source_name="sample_ecommerce.csv")
        codes = {f["code"] for f in report["flags"]}
        expected = {f"ERG-{i:03d}" for i in range(1, 11)}
        self.assertEqual(codes, expected, f"Missing flags: {sorted(expected - codes)}")
        self.assertLess(report["health_score"], 50)

    def test_dead_stock_zero_velocity(self) -> None:
        rows = [
            {
                "row_index": 1,
                "channel": "direct",
                "sku": "STALE-1",
                "currency": "USD",
                "missing_fields": [],
                "revenue": 1000.0,
                "refunds": 0.0,
                "cogs": 200.0,
                "shipping": 50.0,
                "fees": 30.0,
                "ad_spend": 100.0,
                "orders": 10.0,
                "inventory_units": 50.0,
                "daily_velocity": 0.0,
            }
        ]
        report = mod.audit_data(rows)
        self.assertIn("ERG-009", {f["code"] for f in report["flags"]})

    def test_all_output_formats_and_out_file(self) -> None:
        sample = str(ASSETS_DIR / "sample_ecommerce.csv")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            for fmt in ("text", "md", "json", "html"):
                out_file = tmp_path / f"report.{fmt}"
                rc = mod.main([sample, "--format", fmt, "--out", str(out_file)])
                self.assertEqual(rc, 0)
                content = out_file.read_text(encoding="utf-8")
                self.assertGreater(len(content), 100)
                if fmt == "json":
                    parsed = json.loads(content)
                    self.assertIn("health_score", parsed)
                    self.assertIn("flags", parsed)
                elif fmt == "html":
                    self.assertIn("<!DOCTYPE html>", content)
                    self.assertIn("bar-fill", content)
                    self.assertNotIn("http://", content)
                    self.assertNotIn("https://", content)
                elif fmt == "md":
                    self.assertIn("# Ecommerce ROAS Guard Report", content)
                else:
                    self.assertIn("=== Ecommerce ROAS Guard Report ===", content)

    def test_fail_on_exit_codes(self) -> None:
        healthy = str(ASSETS_DIR / "sample_healthy_ecommerce.json")
        flagged = str(ASSETS_DIR / "sample_ecommerce.csv")
        with tempfile.TemporaryDirectory() as tmp:
            out_file = Path(tmp) / "out.txt"
            self.assertEqual(mod.main([healthy, "--fail-on", "info", "--out", str(out_file)]), 0)
            self.assertEqual(mod.main([flagged, "--fail-on", "critical", "--out", str(out_file)]), 1)
            self.assertEqual(mod.main([flagged, "--fail-on", "high", "--out", str(out_file)]), 1)
            self.assertEqual(mod.main([flagged, "--fail-on", "medium", "--out", str(out_file)]), 1)


if __name__ == "__main__":
    unittest.main()
