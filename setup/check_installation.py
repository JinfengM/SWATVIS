"""Read-only SWATVIS 1.2.2 checks. No database or GeoServer connection is opened."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def check(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?",
                        default=Path(os.environ.get("ProgramW6432", "C:/Program Files")) / "SWATVIS 1.2.2")
    args = parser.parse_args()
    root = args.folder.resolve()
    manifest = json.loads((HERE / "checksums.json").read_text(encoding="utf-8"))
    for key, expected in manifest["files"].items():
        check(digest(root / key) == expected, "Different installed file: " + key)
    source = HERE.parent / "src/swat_vector_time_pipeline.py"
    if source.exists():
        public = root / "resources/swat_public.py"
        check(source.read_text(encoding="utf-8") == public.read_text(encoding="utf-8"),
              "Source differs from this checkout")
    example = root / "example"
    worker = root / "resources/runtime/worker/swat-worker/swat-worker.exe"
    result = subprocess.run([str(worker)], input=json.dumps({
        "operation": "inspect", "directory": str(example)
    }), text=True, encoding="utf-8", capture_output=True, timeout=180, check=True)
    data = json.loads(result.stdout)["result"]
    check(data["hruCount"] == 364 and data["rowCount"] == 47320, "Unexpected coverage")
    check(data["geometry"]["field"].upper() == "HRUGIS", "Unexpected join field")
    for key, count, end in [("monthly", 120, "2018-12-01"), ("yearly", 10, "2018-01-01")]:
        period = data["scales"][key]
        check((period["count"], period["start"], period["end"]) ==
              (count, "2009-01-01", end), key)
    print("Verified installed files, HRUGIS, 364 HRUs, 47,320 rows, 120 months and 10 years.")


if __name__ == "__main__":
    main()
