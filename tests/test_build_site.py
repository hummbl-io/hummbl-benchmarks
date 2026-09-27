"""Tests for static edge SPA packaging in hummbl-benchmarks."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


class TestBuildSite(unittest.TestCase):
    def setUp(self) -> None:
        self.public_dir = REPO_ROOT / "public"
        self.api_dir = self.public_dir / "api"

    def test_public_files_exist(self) -> None:
        index_html = self.public_dir / "index.html"
        self.assertTrue(index_html.exists(), "public/index.html must exist")
        self.assertGreater(index_html.stat().st_size, 10000, "public/index.html must not be empty")

        wrangler_toml = REPO_ROOT / "wrangler.toml"
        self.assertTrue(wrangler_toml.exists(), "wrangler.toml must exist")
        content = wrangler_toml.read_text(encoding="utf-8")
        self.assertIn('pages_build_output_dir = "public"', content)
        self.assertIn('name = "hummbl-benchmarks"', content)

        workflow = REPO_ROOT / ".github" / "workflows" / "deploy-pages.yml"
        self.assertTrue(workflow.exists(), "deploy-pages.yml workflow must exist")

    def test_zero_external_runtime_dependencies(self) -> None:
        index_html = (self.public_dir / "index.html").read_text(encoding="utf-8")
        remote_script = re.findall(r'<script[^>]+src=["\'](http[s]?:)?//', index_html, re.IGNORECASE)
        remote_link = re.findall(r'<link[^>]+href=["\'](http[s]?:)?//', index_html, re.IGNORECASE)
        self.assertEqual(len(remote_script), 0, "No external script CDN links allowed")
        self.assertEqual(len(remote_link), 0, "No external stylesheet CDN links allowed")

    def test_api_cdn_artifacts_valid(self) -> None:
        cat_file = self.api_dir / "benchmark_categories.json"
        self.assertTrue(cat_file.exists(), "benchmark_categories.json must exist")
        cats = json.loads(cat_file.read_text(encoding="utf-8"))
        self.assertEqual(len(cats), 4)
        suite_ids = {c["id"] for c in cats}
        self.assertEqual(suite_ids, {"BENCH-GOV", "BENCH-TAX", "BENCH-B120", "BENCH-METH"})

        lb_file = self.api_dir / "model_leaderboard.json"
        self.assertTrue(lb_file.exists(), "model_leaderboard.json must exist")
        lb = json.loads(lb_file.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(lb), 5)


if __name__ == "__main__":
    unittest.main()
