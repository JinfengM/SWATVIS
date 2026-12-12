"""Regression checks using the bundled Rev 591 output.hru (extract output.rar first)."""

import json
import sys
import xml.etree.ElementTree as ET
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import swat_vector_time_pipeline as pipeline


class ExampleRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = ROOT / "example"
        cls.source = cls.directory / "output.hru"
        cls.rows = cls.source.read_text().splitlines()[9:]
        cls.frame = pipeline.read_hru_strict_frame(cls.source)

    def test_full_width_values(self):
        self.assertEqual(len(self.rows), 47684)
        for field, start, end in [("surq_gen", 204, 214), ("syld", 324, 334)]:
            expected = np.array([float(row[start:end]) for row in self.rows])
            np.testing.assert_array_equal(self.frame[field].astype(float), expected)

    def test_all_example_values(self):
        # Rev 591 example only: the numeric suffix has whitespace between values.
        fields = pipeline.HRU_OUTPUT_FIELDS[6:]
        self.assertEqual(len(fields), 79)
        parsed = pipeline.cast_hru_frame(self.frame.copy())[fields].to_numpy(dtype=float)
        self.assertEqual(parsed.shape, (47684, 79))
        for index, row in enumerate(self.rows):
            tokens = row[34:].split()
            self.assertEqual(len(tokens), 79, f"source line {index + 10}")
            expected = np.asarray(tokens, dtype=float)
            if not np.array_equal(parsed[index], expected):
                self.fail(f"Numeric mismatch on source line {index + 10}")

    def test_large_identifiers(self):
        row = "PAST12345 0000100071234512345" + self.rows[0][29:]
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "output.hru"
            sample.write_text("\n" * 9 + row + "\n")
            rec = pipeline.read_hru_strict_frame(sample).iloc[0]
        self.assertEqual(
            (rec.hru, rec.gis, rec["sub"], rec.mgt),
            ("12345", "000010007", "12345", "12345"),
        )

    def test_summary_block(self):
        clean = pipeline.strip_run_summary(self.frame, self.directory / "file.cio")
        self.assertEqual(len(clean), 47320)
        self.assertEqual(
            len(pipeline.strip_run_summary(clean, self.directory / "file.cio")),
            len(clean),
        )
        bad = self.frame.copy()
        bad.loc[bad.index[-1], "mon"] = "9.0"
        with self.assertRaises(ValueError):
            pipeline.strip_run_summary(bad, self.directory / "file.cio")

    def test_summary_coverage_and_position(self):
        rows = self.frame
        duplicate = rows.copy()
        duplicate.loc[duplicate.index[-1], "gis"] = rows.iloc[-2].gis
        displaced = pd.concat([rows.iloc[-364:], rows.iloc[:-364]], ignore_index=True)
        for bad in (rows.iloc[:-1], duplicate, displaced):
            with self.assertRaisesRegex(ValueError, "summary"):
                pipeline.strip_run_summary(bad, self.directory / "file.cio")

    def test_schema_path(self):
        cfg = pipeline.load_yaml(ROOT / "src/swat_vector_time_config.example.yaml")
        self.assertEqual(ROOT / "src" / cfg["schema_sql"], pipeline.DEFAULT_SCHEMA_SQL)
        self.assertTrue(pipeline.DEFAULT_SCHEMA_SQL.is_file())

    def test_daily_rollover(self):
        lines = (self.directory / "file.cio").read_text().splitlines()
        with tempfile.TemporaryDirectory() as tmp:
            cio = Path(tmp) / "file.cio"
            for i, line in enumerate(lines):
                for key, value in (("NYSKIP", 0), ("IDAF", 365)):
                    if "| " + key in line:
                        lines[i] = f"{value:16}    |" + line.split("|", 1)[1]
            cio.write_text("\n".join(lines))
            data = pd.DataFrame({"hru": [1, 2] * 3, "mon": [365, 365, 366, 366, 1, 1]})
            result = pipeline.add_time_columns(data, 1, cio)
            self.assertEqual(list(map(str, result.sim_time)),
                             ["2008-12-30"] * 2 + ["2008-12-31"] * 2 + ["2009-01-01"] * 2)
            data.loc[3, "mon"] = 1
            with self.assertRaisesRegex(ValueError, "calendar"):
                pipeline.add_time_columns(data, 1, cio)

    def test_daily_calendar(self):
        data = pd.DataFrame({"hru": [1, 1, 1], "mon": [1, 2, 3]})
        dates = pipeline.add_time_columns(data, 1, self.directory / "file.cio")
        self.assertEqual(
            list(map(str, dates.sim_time)), ["2009-01-01", "2009-01-02", "2009-01-03"]
        )

    def test_mapping_failures(self):
        gdf, field, *_ = pipeline.read_aoi_frame(
            {"task": {"aoi_shapefile": self.directory / "geometry" / "fullhru.shp"}}
        )
        frame = pipeline.parse_hru_output(self.directory)
        self.assertEqual(
            pipeline.validate_hru_mapping(gdf, field, frame)["time_steps"], 130
        )
        with self.assertRaises(ValueError):
            pipeline.validate_hru_mapping(pd.concat([gdf, gdf.iloc[:1]]), field, frame)
        empty = gdf.copy()
        empty.loc[empty.index[0], "geometry"] = None
        with self.assertRaises(ValueError):
            pipeline.validate_hru_mapping(empty, field, frame)
        damaged = frame.copy()
        damaged.iloc[1] = damaged.iloc[0]
        with self.assertRaises(ValueError):
            pipeline.validate_hru_mapping(gdf, field, damaged)

    def test_truncation_impact(self):
        # Reconstruct the old rightmost-six-character reads only in this test.
        annual = self.frame.mon.str.fullmatch(r"[0-9]{4}")
        in_2012 = self.frame.mon.eq("2012")
        self.assertEqual(annual.sum(), 3640)
        self.assertEqual(in_2012.sum(), 364)
        for field, end, total, affected, old_max, new_max in [
            ("surq_gen", 214, 84, 25, 99.541, 167.470),
            ("syld", 334, 29, 4, 90.938, 305.598),
        ]:
            old = pd.Series([float(row[end - 6:end]) for row in self.rows])
            fixed = self.frame[field].astype(float)
            changed = old.ne(fixed)
            self.assertEqual(changed.sum(), total)
            self.assertEqual((changed & in_2012).sum(), affected)
            self.assertEqual(old[annual].max(), old_max)
            self.assertEqual(fixed[annual].max(), new_max)
            if field == "surq_gen":
                # The former ten-class scheme used the pooled 90th percentile.
                cutoff = np.percentile(old[annual], 90)
                self.assertAlmostEqual(cutoff, 38.621)
                below = changed & in_2012 & old.le(cutoff)
                self.assertEqual(below.sum(), 10)
                levels = pipeline.compute_levels(fixed[annual], 10, "quantile")
                self.assertEqual(levels[-2], 61.825)
                self.assertTrue(fixed[below].gt(levels[-2]).all())
                example = in_2012 & self.frame.gis.eq("000240011")
                self.assertEqual(old[example].item(), 3.389)
                self.assertEqual(fixed[example].item(), 103.389)

    def test_annual_sediment_persistence(self):
        annual = self.frame[self.frame.mon.str.fullmatch(r"[0-9]{4}")]
        yields = annual.pivot(index="gis", columns="mon", values="syld").astype(float)
        self.assertEqual(yields.shape, (364, 10))
        self.assertFalse(yields.isna().any().any())
        levels = pipeline.compute_levels(yields.to_numpy().ravel(), 10, "quantile")
        self.assertEqual(levels[-2], 9.168)
        high = yields.gt(levels[-2])
        self.assertEqual(high["2012"].sum(), 47)
        self.assertEqual(high["2015"].sum(), 44)
        self.assertEqual((high["2012"] & high["2015"]).sum(), 43)
        years = ["2012", "2013", "2014", "2015"]
        self.assertEqual(high[years].all(axis=1).sum(), 23)
        self.assertEqual(yields.loc["000010006", years].tolist(),
                         [10.765, 3.113, 2.520, 9.587])

    def test_zero_heavy_classification(self):
        annual = self.frame.mon.str.fullmatch(r"[0-9]{4}")
        monthly = self.frame.mon.isin(map(str, range(1, 13)))
        for field, end, mask, zeros, empty in [
            ("surq_gen", 214, monthly, 36149, 7),
            ("surq_gen", 214, annual, 1419, 2),
            ("syld", 334, monthly, 37300, 7),
            ("syld", 334, annual, 1523, 3),
        ]:
            values = self.frame.loc[mask, field].astype(float).to_numpy()
            self.assertEqual(np.count_nonzero(values == 0), zeros)
            # Reconstruct the earlier six-character input and nudged percentiles.
            old = np.array([float(row[end - 6:end]) for row in self.rows])[mask]
            breaks = np.round(np.percentile(old, np.arange(10, 101, 10)), 6)
            for i in range(1, len(breaks)):
                if breaks[i] <= breaks[i - 1]:
                    breaks[i] = round(breaks[i - 1] + 1e-6, 6)
            self.assertEqual(10 - np.unique(np.searchsorted(breaks, old)).size, empty)
            levels = pipeline.compute_levels(values, 10, "quantile")
            self.assertEqual(len(levels), 10)
            self.assertTrue(set(levels).issubset(values))
            counts = np.bincount(np.searchsorted(levels, values), minlength=10)
            self.assertEqual(counts[0], zeros)
            self.assertTrue(np.all(counts > 0))

    def test_duplicate_break_removal(self):
        values = [0] * 90 + [0.001] * 9 + [0.002]
        self.assertEqual(pipeline.compute_levels(values, 10, "quantile"), [0, 0.001, 0.002])

    def test_zero_only_classification(self):
        self.assertEqual(pipeline.compute_levels([0] * 364, 10, "quantile"), [0])

    def test_figure_class_occupancy(self):
        config = (ROOT / "src/result_display/geoserver_config.js").read_text()
        published = json.loads(config.split("=", 1)[1].strip().rstrip(";"))
        frame = pipeline.parse_hru_output(self.directory)
        for field, year, month, expected in [
            ("surq_gen", 2012, None, [32, 59, 11, 32, 39, 30, 28, 54, 36, 43]),
            ("surq_gen", 2012, 9, [164, 18, 31, 28, 16, 31, 24, 22, 29, 1]),
            ("surq_gen", 2015, 9, [207, 3, 3, 11, 26, 31, 21, 6, 36, 20]),
            ("syld", 2012, None, [73, 36, 18, 34, 32, 29, 30, 41, 24, 47]),
            ("syld", 2015, None, [39, 50, 30, 24, 35, 41, 40, 32, 29, 44]),
        ]:
            scale = "monthly" if month else "yearly"
            group = frame[frame.iprint == (0 if month else 2)]
            levels = pipeline.compute_levels(group[field], 10, "quantile")
            info = next(s for s in published[field]["scales_info"] if s["scale"] == scale)
            self.assertEqual(levels, info["levels"])
            selected = group[group.sim_year == year]
            if month:
                selected = selected[selected.sim_mon == month]
            self.assertEqual(selected.gis.nunique(), 364)
            counts = np.bincount(np.searchsorted(levels, selected[field]), minlength=10)
            self.assertEqual(counts.tolist(), expected)

    def test_legend_boundary_consistency(self):
        levels = [0, 0.001, 1234.561, 1234.562]
        style = pipeline.sld_style("test", "syld", levels, pipeline.default_colors(4))
        rules = ET.fromstring(style).findall(".//{*}Rule")
        self.assertEqual([r.findtext("{*}Title") for r in rules],
                         ["0", "(0, 0.001]", "(0.001, 1234.561]", "(1234.561, 1234.562]"])
        for i, rule in enumerate(rules):
            upper = rule.findtext(".//{*}PropertyIsLessThanOrEqualTo/{*}Literal")
            self.assertEqual(float(upper), levels[i])
            if i:
                lower = rule.findtext(".//{*}PropertyIsGreaterThan/{*}Literal")
                self.assertEqual(float(lower), levels[i - 1])

    def test_occupied_classes(self):
        for field in ("syld", "surq_gen"):
            for group in (
                self.frame[self.frame.mon.str.fullmatch(r"[0-9]{4}")],
                self.frame[self.frame.mon.isin(map(str, range(1, 13)))],
            ):
                values = group[field].astype(float)
                levels = pipeline.compute_levels(values, 10, "quantile")
                self.assertEqual(levels[0], 0)
                self.assertEqual(
                    len(np.unique(np.searchsorted(levels, values))), len(levels)
                )
                self.assertEqual(levels[-1], values.max())


if __name__ == "__main__":
    unittest.main()
