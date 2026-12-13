"""Time five publications of the bundled example in a dedicated test deployment."""
import argparse
import json
from pathlib import Path
import runpy
import statistics
import sys
from time import perf_counter
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import swat_vector_time_pipeline as pipeline


def measure(cfg):
    args = argparse.Namespace(init_db=False, schema_sql=None, skip_import=False,
                              skip_geoserver=False, display_config=None, skip_display_config=False)
    validate = pipeline.validate_hru_mapping
    publish = pipeline.publish

    def checked(*args, **kwargs):
        result = validate(*args, **kwargs)
        marks.append(perf_counter())
        return result

    def publishing(*args, **kwargs):
        marks.append(perf_counter())
        return publish(*args, **kwargs)

    with patch.object(pipeline, "validate_hru_mapping", checked), patch.object(pipeline, "publish", publishing):
        marks = [perf_counter()]
        pipeline.run_pipeline(cfg, args)
        marks.append(perf_counter())
    return [b-a for a, b in zip(marks, marks[1:])] + [marks[-1]-marks[0]]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-c", "--config", required=True)
    parser.add_argument("--publish-example", action="store_true", required=True,
                        help="Replace the yanjiga test task and its layers five times")
    args = parser.parse_args()
    cfg = pipeline.load_yaml(args.config)
    if (cfg["task"]["name"] != "yanjiga" or cfg["publish"]["workspace"] != "swat"
            or sorted(cfg["task"]["variables"]) != ["surq_gen", "syld"]):
        raise ValueError("Use the two-variable Yanjiga example")
    runs = []
    for i in range(5):
        runs.append(measure(cfg))
        print("Run", i+1, runs[-1], file=sys.stderr, flush=True)
    totals = [row[-1] for row in runs]
    sys.argv = ["verify_publication.py", "-c", args.config]
    verified = runpy.run_path(str(Path(__file__).with_name("verify_publication.py")))
    timings = []
    frames = [("surq_gen", "yearly", "2012-01-01"), ("surq_gen", "monthly", "2012-09-01"),
              ("surq_gen", "monthly", "2015-09-01"), ("syld", "yearly", "2012-01-01"),
              ("syld", "yearly", "2015-01-01")]
    for frame in frames:
        start = perf_counter()
        verified["wms"](*frame)
        timings.append(1000 * (perf_counter()-start))
    print(json.dumps(dict(columns_s=["prepare", "store", "publish", "total"], runs_s=runs,
                          means_s=list(map(statistics.mean, zip(*runs))), sd_s=statistics.stdev(totals),
                          repeat_mean_s=statistics.mean(totals[1:]), frames=frames, getmap_ms=timings,
                          mean_ms=statistics.mean(timings), sd_ms=statistics.stdev(timings))))
