"""Exercise the publisher and browser offline, with database and REST calls stubbed."""
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import swat_vector_time_pipeline as pipeline


def sample_scales(db, table, task, variable, bins, method):
    scales = ["monthly"] if variable == "precip" else ["monthly", "yearly"]
    return [dict(scale=scale, time=["2012-01-01", "2013-01-01"], levels=[0, 10])
            for scale in scales]


class ViewerTest(unittest.TestCase):
    def test_configured_variable(self):
        cfg = pipeline.load_yaml(ROOT / "src/swat_vector_time_config.example.yaml")
        variables = ["syld", "surq_gen", "precip"]
        cfg["task"]["variables"] = variables
        cfg["publish"]["colors"] = ["#123456", "#abcdef"]
        with (patch.object(pipeline, "GeoServerPublisher") as publisher,
              patch.object(pipeline, "table_columns", return_value=set(variables)),
              patch.object(pipeline, "db_bbox", return_value="118,44,119,45"),
              patch.object(pipeline, "simulation_config", side_effect=sample_scales)):
            publisher.return_value.bbox.return_value = None
            config = pipeline.publish(cfg)
        with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
            site = Path(folder) / "viewer"
            shutil.copytree(ROOT / "src/result_display", site)
            pipeline.write_display_config(site / "geoserver_config.js", config)
            browser = pw.chromium.launch(channel=os.getenv("SWAT_BROWSER"))
            page = browser.new_page()
            page.route("http**/*", lambda route: route.abort())
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto((site / "index.html").as_uri())
            self.assertEqual(page.locator("#dataType option").count(), 3)
            self.assertEqual(page.input_value("#timeScale"), "yearly")
            page.select_option("#dataType", "precip")
            self.assertEqual(page.inner_text("#dataType option:checked"), "Precipitation (PRECIP)")
            self.assertEqual(page.inner_text("#legendTitle"), "PRECIP (mm)")
            self.assertEqual(page.locator(".legend-value").all_text_contents(), ["(0, 10]", "0"])
            self.assertEqual(page.evaluate("[1234.561, 1234.562].map(formatLegendValue)"),
                             ["1234.561", "1234.562"])
            self.assertEqual(page.locator("#timeScale option").count(), 1)
            self.assertEqual(page.input_value("#timeScale"), "monthly")
            self.assertEqual(page.locator(".legend-color").first.evaluate(
                "element => element.style.backgroundColor"), "rgb(171, 205, 239)")
            page.click("#toggleComparison")
            page.locator("#comparisonTimelineSlider").evaluate(
                "s => {s.value = 1; s.dispatchEvent(new Event('input'))}")
            for layer, date in [("wmsLayer", "2012-01-01"), ("comparisonWmsLayer", "2012-02-01")]:
                params = page.evaluate(layer + ".getSource().getParams()")
                self.assertEqual(params["viewparams"], f"sim_time:{date};scale:monthly")
                self.assertEqual(params["LAYERS"], config["precip"]["scales_info"][0]["layers"])
            page.select_option("#dataType", "surq_gen")
            page.select_option("#timeScale", "yearly")
            self.assertEqual(page.inner_text("#legendTitle"), "SURQ_GEN (mm)")
            self.assertEqual(errors, [])
            browser.close()


if __name__ == "__main__":
    unittest.main()
