# SWATVIS

SWATVIS publishes HRU-level SWAT2012 results as dated WMS maps. This release targets the fixed-width output layout in the bundled Yanjiga example (SWAT2012 Rev 591). Check other writers against the regression test before using their outputs. SWAT+ uses different files.

## Software and documentation

This repository contains **SWATVIS V1.1.1** (source) and **[SWATVIS 1.2.2 for Windows](setup/README.md)** (offline installer). The desktop application uses the same [Python processing module](src/swat_vector_time_pipeline.py) with a desktop adapter for local services. Use the Windows guide for the bundled example or follow the source instructions below.

## Choose your user path

**Viewing a published site.** Open the URL supplied by the publisher. Choose SYLD (sediment yield, t/ha) or SURQ_GEN (surface runoff, mm), select Monthly or Yearly, and move the timeline. Select the ⇆ button for two dates with a shared map extent and legend. The globe switches among a plain background, OpenStreetMap and satellite imagery. The date on an annual map represents the full year.

**Publishing a simulation.** The initial setup requires a working Python environment, a spatial database, and a map server. A database or server administrator may need to help with installation, privileges, network access, and hosting. Once these services are ready, each new task uses a configuration file and one publication command.

### Path to the first map

1. For the paper, open the fixed commit linked in metadata C2 and download that revision as a ZIP file. To construct the exact archive URL, replace `/tree/COMMIT` in the C2 link with `/archive/COMMIT.zip`, retaining the same 40-character commit ID. Unpack the archive. It contains the V1.1.1 source, the verification scripts and the Windows instructions. Use the separate installer link above for the Windows executable. From the repository root, extract `example/output.rar` into `example/` using a RAR-capable extractor or copy `setup/example/output.hru` to `example/output.hru`. The file must be beside `file.cio`. The polygon shapefile and its sidecars are in `example/geometry/`.
2. In a terminal, change directory to `src`. Run `conda env create -f environment.yml`, followed by `conda activate swat-postproc-env`. The supplied environment pins Python 3.10.18. The revision benchmark used Python 3.12.11.
3. Prepare a PostgreSQL database with PostGIS and pgcrypto available. The schema is `src/sql/swat_vector_time_schema.sql`. An administrator can apply it to the target database and grant the publisher access to the two tables. Set `initialize_schema: false` if it is managed separately.
4. Start GeoServer with the PostGIS datastore available. Its host must reach the database. The publishing account needs permission to create the workspace, datastore, SQL Views and styles.
5. Copy `swat_vector_time_config.example.yaml` to `swat_vector_time_config.yaml` in `src`. Edit only the private copy. Set database and GeoServer connections, public-facing GeoServer URL and task name. The sample paths resolve when commands run in `src`. Keep the HRU GIS identifiers as text, including leading zeros.
6. Run `python swat_vector_time_pipeline.py -c swat_vector_time_config.yaml`. The publisher checks the geometry/record identifiers and coverage before replacing the task rows. It writes both tables in one transaction. Review any error before rerunning. Reusing a task name replaces its previous results.
7. Check the log for **364 polygons, 130 complete time steps, and 47,320 records**. The two example layers each have a monthly and an annual style. The generated `result_display/geoserver_config.js` contains endpoints, dates, class limits and colours.
8. From `src`, run `python -m http.server 8000 --bind 127.0.0.1 --directory result_display`, then open `http://127.0.0.1:8000/`. For a public site, serve that directory with a web server and use a GeoServer URL reachable from the audience's browsers.
9. Select **SYLD → Yearly → ⇆**. Move the two sliders to 2012 and 2015. Use the same legend for both dates. To identify the HRU associated with a stored value, query the published SQL View (GIS field) or the PostGIS tables.

### Publishing a revised simulation

The [annotated configuration](src/swat_vector_time_config.example.yaml) separates the model inputs from the service settings. For the example, `task.swat_dir` contains `output.hru` and `file.cio` from the same run. The path in `task.aoi_shapefile` points to `geometry/fullhru.shp` and `task.hru_id_field` identifies the field that matches the GIS codes. Keep the Shapefile sidecars together. For the offline application, follow [Try the example dataset](setup/README.md#try-the-example-dataset).

| What changed? | What to do from `src` with the services running |
| --- | --- |
| New or corrected model output | Check the paths, identifier field and variables in your private YAML file. Repeat step 6 with the complete input files. Reusing the task name replaces the previous rows. |
| Only the style changed | Edit the style settings and run the step 6 command with `--skip-import` to reuse the existing rows. |
| Earlier imports lost leading digits | Import again from the original `output.hru` using step 6 without `--skip-import`. In the Windows application choose **Import and publish**. Changing a style cannot restore truncated values. |

The importer checks polygon identifiers and period coverage before replacing the two sets of database rows. The database transaction covers the polygon and time-series writes. GeoServer publication and generation of the viewer configuration follow separately. Check the generated layers and viewer as in steps 7–9.

## Configuration and data checks

- The annotations in `src/swat_vector_time_config.example.yaml` describe each setting. The database is initialized from `src/sql/`. `--skip-import` reuses previously imported data. `--skip-geoserver` runs the import alone. `--display-config PATH` sets the output location.
- The case contains 43,680 monthly records and 3,640 annual summaries after a one-year warm-up. The final block has one average annual summary per HRU, marked `10.0`. The importer checks the marker and the set of identifiers before excluding this block. The browser supports monthly and annual data.
- Set `publish.class_bins` to the maximum number of classes. For the example's nonnegative variables, zero receives its own class when present and more than one class is requested. Positive quantiles use observed upper bounds. Duplicate bounds collapse. `equal_interval` is also available. `publish.colors` accepts an ordered list of six-digit hexadecimal colours from low to high. The server and client use the same colours. The viewer builds the menu from the published configuration. See the example below.
- After extracting the example, run `python -m unittest discover -s ../tests` from `src`. The regression checks read both full-width fields from every source row, exercise wider identifiers, invalid input, daily warm-up dates, and verify that all example classes contain observations.
- For a source-to-map check, match GIS, scale, and date. For example, line 14052 (one-based, including nine header lines) has GIS 000170011 and annual SYLD 205.246 for 2011. Query `swat_hru_timeseries` using this GIS, `iprint=2`, and `sim_time='2011-01-01'`. Request the SYLD layer with `viewparams=sim_time:2011-01-01;scale:yearly` and its yearly style. Each positive interval excludes its lower bound and includes its upper bound.

## Reproducing the published example

After step 1, run `python tests/check_reported_values.py` from the repository root with Python 3.10 or later. This standard-library check reads the three source lines in Table 1 and the January record for GIS 000170011. It also recalculates the stage means, first and repeat publication times, and sample standard deviations from [the recorded measurements](tests/benchmark_results.json). It does not query running services or time a new deployment. For the database values and rendered colours, use the publication checks below.

| Manuscript result | How to check it | What the check covers |
| --- | --- | --- |
| Input values and class limits | Run `python tests/test_example.py -v` after extracting the example. | Fixed-width parsing, period handling, HRU checks and class membership. |
| Table 1 | Follow the publication check below or the [Windows guide](setup/README.md). | The source workflow checks the database, WFS values and WMS colours. The desktop map check uses the exported configuration and requires no database login. |
| Figures 5 and 6 | Run `python tests/check_case.py` from the repository root. | Counts from the model records and annual histories for the 43 HRUs. This check runs offline. |
| Processing times | See [publication and retrieval timings](#publication-and-retrieval-timings). | The recorded runs measure the source publisher and individual map requests. They exclude installation and interactive use. |

From `src`, run `python ../tests/verify_publication.py -c swat_vector_time_config.yaml` after publication. This read-only example check queries three reported source lines, the PostGIS table, the GeoServer SQL View over WFS, and the rendered WMS colour inside each HRU. It also prints every GIS identifier classified in the highest annual SYLD class at both selected dates. It requires Pillow for decoding PNG images (`python -m pip install Pillow` if needed).

## Publication and retrieval timings

The timings in Section 3 refer to the command-line publisher. They exclude installation, service startup and browser display. The [recorded measurements](tests/benchmark_results.json) give all five stage totals and the five map requests.

To repeat the measurements, use an empty test database and a fresh GeoServer catalog with direct GeoWebCache integration disabled. Start the services, prepare the two-variable example as in steps 1–5 and install Pillow. From `src`, run:

```text
python ../tests/benchmark_example.py -c swat_vector_time_config.yaml --publish-example
```

This replaces the Yanjiga test task and its layers five times. The first run creates the resources. Four runs reuse them. In each run the timer starts on entering the pipeline, records a boundary after the identifier checks and another before service publication, and stops after writing the viewer configuration. The script then runs the Table 1 verification and times five untiled 931 × 1000 pixel WMS requests in figure order, including response transfer. Caches are left intact. The final JSON line gives the individual measurements, means and sample standard deviations.

## Configuring a third variable

OWS4SWAT demonstrated OGC publication of subbasin results, SWATOnline supports web
exploration, and QSWAT maps results in QGIS. SWATVIS packages a repeatable route
from archived SWAT2012 HRU records to a checked spatial join, dated WMS layers
and a configured viewer. GeoServer provides the SQL View mechanism. The query
uses both date and scale because January and the annual summary share 1 January.

Add `precip` to `task.variables` in the example YAML. The supplied
`task.variable_metadata.precip` sets the label to Precipitation and unit to mm.
Republish and reload the viewer. Choose Precipitation (PRECIP) and check the
PRECIP (mm) legend. No HTML or JavaScript edits are required. Use lower-case
column keys for numeric fields already parsed and stored by the publisher.
Supply the correct units for other variables. A missing label falls back to
the column code. The first configured variable with monthly or yearly data
opens by default. The viewer honours publish.default_scale when available,
keeps the current scale when switching variables if possible, and reads colours
from the same per-scale configuration used to build the GeoServer styles.
Older configurations retain the two original unit defaults. Daily-only series
are excluded from the menu. The Windows desktop application has its own controls and local services.

To run the offline browser regression, install Playwright in the publisher
environment (`python -m pip install playwright` and `python -m playwright install chromium`).
From the root, run `python tests/check_viewer.py -v`. Database and GeoServer REST
calls use test doubles. The test runs the publisher and loads its generated
configuration in a real browser. It checks the third selector, unit, colour,
available scales and the two WMS parameter sets. It does not check server-rendered pixels.

## Checking the importer and viewer

Run the following from the repository root after extracting `example/output.rar`
into `example/`.

1. Run `python tests/test_example.py -v`. The example has 47,684 source rows.
   `test_all_example_values` independently splits the numeric text after column 34
   on whitespace and compares all 79 values per row (3,767,036 values) before
   summary removal. This cross-check requires the spacing in this particular file.
   `test_mapping_failures` checks the 130 retained periods and expects rejection
   of a repeated polygon identifier, a missing geometry and a duplicated record
   that displaces another HRU within one period.
2. For the transaction test, use a local PostGIS test database on 127.0.0.1 with
   the postgis extension enabled and permission to create a schema. Set PGUSER,
   PGDATABASE and, if needed, PGPORT and PGPASSWORD locally. Run
   `python tests/check_transactions.py -v`. The test creates a uniquely named
   schema with two small tables and imports 364 polygons and 4,732 records for
   the first year. It hides the temporary output.hru, then restores the file and
   forces a database constraint failure on time-series insertion. After each
   failure it compares the complete rows and PostgreSQL row versions (xmin)
   in both tables with the initial snapshot. It removes its schema on exit.
   This exercises the importer only. No GeoServer connection is needed.
3. For the viewer, follow step 9 above. Change the right date and confirm the
   left date stays fixed. Pan either map and check the other follows. In the
   browser console run `[0, 0.000001, 0.001, 205.246, 10000].map(formatLegendValue)`.
   Expect `["0", "1e-6", "0.001", "205.246", "1e+4"]`. See
   `src/result_display/app_wms.js` for the label formatter and view synchronization.

## Reproducing the truncation and persistence checks

Extract `example/output.rar` as above. From the root,
run `python tests/test_example.py -v`. No database or map service is required.

- `test_truncation_impact` reads the last six characters of each original
  ten-character field to reproduce the earlier error. Across 47,684 source
  records, 84 SURQ_GEN and 29 SYLD values differ. The 2012 annual block has
  25 and 4 differences respectively. Ten of those 25 runoff values were at
  or below the former top-class boundary (38.621 mm, pooled 90th percentile).
  All ten corrected values exceed the revised boundary (61.825 mm). Annual
  maxima change from 99.541 to 167.470 mm and from 90.938 to 305.598 t/ha.
- `test_annual_sediment_persistence` uses only four-digit annual markers,
  excluding the final 10.0 summary. The 2009–2018 pooled SYLD threshold is
  9.168 t/ha. Of 47 HRUs above it in 2012 and 44 in 2015, 43 occur in both
  sets and 23 exceed it in every year from 2012 through 2015.

These tests check source values and class membership. Use the separate
`verify_publication.py` procedure above for the three live service checks.

## Checking the legends in Figures 4–6

Run `python tests/test_example.py -v` from the repository root
after extracting the example. Use the shipped `geoserver_config.js` for this
comparison, before replacing it with a different publication.

- `test_zero_heavy_classification` reconstructs the earlier six-character
  input and the former 0.000001 adjustment to tied quantiles. In monthly
  and annual runoff the old legends had 7 and 2 empty classes. Monthly
  and annual sediment yield had 7 and 3. The corrected example has none.
- `test_figure_class_occupancy` checks the recalculated breaks against the
  viewer configuration, then compares the ten HRU counts for each of the
  five plotted dates and variables. All 50 counts are positive. These are
  record counts, not counts of pixels in a rendered image. Other dates may
  use fewer colours because each scale shares one legend across dates.
- The tied and all-zero fixtures check that duplicate limits collapse and
  a constant zero series has one class. `test_legend_boundary_consistency`
  checks SLD labels and filter operators. The separate browser test above
  checks zero, the (lower, upper] notation and closely spaced boundaries.

## Reproducing the worked examples

Extract `example/output.rar` as described
above and run these commands from the repository root in the Python environment.
The first two commands require no running services or browser.

1. `python tests/check_case.py` checks the polygon identifiers and prints
   the September 2012 maximum SURQ_GEN (GIS 000140007, 20.467 mm) and the
   pooled monthly limits. The value falls in (19.356, 106.814] mm.
   For Figure 5, the script counts HRUs with zero runoff and those above
   the shared upper-class threshold of 19.356 mm. In September 2012 the
   counts are 164 and 1, respectively. In September 2015 they are 207 and
   20. Each map covers 364 HRUs. These are counts of model units, not
   percentages of basin area.
   For GIS `000170011`, the same command checks two SYLD records in
   `output.hru` (lines 9684 and 14052, counting the nine header lines).
   SWATVIS assigns both records `sim_time=2011-01-01`. The January record
   (`scale=monthly`) has 0.000 t/ha and the annual record (`scale=yearly`)
   has 205.246 t/ha. The offline check distinguishes them by their parsed
   reporting scales. It does not send a request to GeoServer.

   The annual SYLD limits use all 3,640 annual records. Above 9.168 t/ha,
   47 HRUs qualify in 2012 and 44 in 2015. The output lists all 43 common
   identifiers with four annual values and a count of years above the limit.
   Read GIS as text to retain leading zeros. Only 23 qualify in every year
   from 2012 through 2015. Compare 000010006 (two years) and 000010007 (four).
   This checks the input and class assignment. Use the publication verification
   procedure above to check PostGIS, GeoServer and rendered polygons.
2. `python tests/test_example.py -v` also checks that an absent summary block
   leaves the records intact and rejects an incorrect marker, incomplete or
   duplicate coverage and a displaced block. Synthetic daily records exercise
   the skipped year and a late start across 31 December 2008 (day 366).
   The schema test resolves the example path relative to `src/`.
3. With Playwright and a browser installed as above, run
   `python tests/check_viewer.py -v`. The offline calendar test moves the two
   runoff sliders in opposite directions in America/Chicago and Asia/Shanghai.
   It checks each pane's outgoing layer parameters for all 120 months and
   ten years against independently constructed dates. Network requests are
   blocked, so this test measures neither map rendering nor response time.

## License and source

Apache License 2.0. See [LICENSE](LICENSE). The source and example are distributed together.
