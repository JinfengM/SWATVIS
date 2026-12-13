"""Check the paper's input examples and recorded timings without running services."""
import json
from math import isclose
from pathlib import Path
from statistics import mean, stdev

ROOT = Path(__file__).resolve().parents[1]


def check_source(path):
    lines = path.read_text().splitlines()
    if len(lines) != 47684 + 9 or "591" not in lines[1]:
        raise ValueError("Expected the bundled Rev 591 output with nine header lines")
    for line, gis, marker, variable, start, expected in [
        (11664, "000010007", "7", "SURQ_GEN", 205, "106.227"),
        (12016, "000260016", "7", "SYLD", 325, "207.012"),
        (14052, "000170011", "2011", "SYLD", 325, "205.246"),
        (9684, "000170011", "1", "SYLD", 325, "0.000"),
    ]:
        row = lines[line - 1]
        value = row[start - 1:start + 9].strip()
        if (row[10:19], row[29:34].strip(), value) != (gis, marker, expected):
            raise ValueError(f"Unexpected source record at line {line} for {gis}")
        print(f"Line {line}: {gis} {variable} {value}")


def check_times(path):
    data = json.loads(path.read_text())
    runs, requests = data["runs_s"], data["getmap_ms"]
    if data["columns_s"] != ["prepare", "store", "publish", "total"]:
        raise ValueError("Unexpected order of publication stages")
    if len(runs) != 5 or len(requests) != 5 or len(data["frames"]) != 5:
        raise ValueError("Expected five publications and five map requests")
    for row in runs:
        if len(row) != 4 or not isclose(sum(row[:3]), row[3]):
            raise ValueError(f"Invalid publication stage totals: {row}")
    totals = [r[3] for r in runs]
    computed = [mean(column) for column in zip(*runs)]
    computed += [stdev(totals), totals[0], mean(totals[1:]), mean(requests), stdev(requests)]
    archived = data["means_s"] + [data["sd_s"], totals[0], data["repeat_mean_s"],
                                   data["mean_ms"], data["sd_ms"]]
    if len(archived) != len(computed) or not all(map(isclose, computed, archived)):
        raise ValueError("The recorded summaries disagree with the individual runs")
    if [round(x, 2) for x in computed] != [5.14, 14.30, 1.07, 20.51, 0.62, 21.44, 20.27, 142.50, 26.98]:
        raise ValueError("Recorded times differ from the manuscript")
    print("Publication (s), prepare/store/publish/total/SD/first/repeats:",
          " ".join(f"{x:.2f}" for x in computed[:7]))
    print(f"GetMap (ms), mean/SD: {computed[7]:.2f} {computed[8]:.2f}")


if __name__ == "__main__":
    check_source(ROOT / "example/output.hru")
    check_times(ROOT / "tests/benchmark_results.json")
