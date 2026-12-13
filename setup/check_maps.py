"""Read-only Table 1 check using a running local SWATVIS desktop session."""
import argparse
import bisect
import io
import json
import re
from pathlib import Path

import requests
from PIL import Image
from shapely.geometry import shape


def require(ok, message):
    if not ok:
        raise ValueError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path, help="Export map configuration in SWATVIS")
    parser.add_argument("--example", type=Path, default=Path(__file__).parent / "example")
    args = parser.parse_args()
    # Read the JSON assignment without executing JavaScript.
    raw = args.config.read_text(encoding="utf-8-sig")
    data = json.loads(raw.split("const GEOSERVER_CONFIG = ", 1)[1].strip().rstrip(";"))
    lines = (args.example / "output.hru").read_bytes().splitlines()
    session = requests.Session()
    session.trust_env = False

    def get(url, **params):
        response = session.get(url, params=params, timeout=30, allow_redirects=False)
        require(response.status_code == 200, "Local map request failed")
        return response

    for line, field, scale, date, expected_gis, expected in [
        (11664, "surq_gen", "monthly", "2011-07-01", "000010007", 106.227),
        (12016, "syld", "monthly", "2011-07-01", "000260016", 207.012),
        (14052, "syld", "yearly", "2011-01-01", "000170011", 205.246),
    ]:
        record = lines[line - 1]
        gis = record[10:19].decode("ascii")
        value = float(record[204:214] if field == "surq_gen" else record[324:334])
        require((gis, value) == (expected_gis, expected), "Check the example file")
        entry = data[field]
        url = entry["url_info"]["base_url"]
        require(re.fullmatch(r"http://127[.]0[.]0[.]1:[0-9]+/geoserver/swat_[a-f0-9]+/wms", url),
                "Use the desktop export from the current SWATVIS session")
        sc = next(s for s in entry["scales_info"] if s["scale"] == scale)
        vp = f"sim_time:{date};scale:{scale}"
        features = get(url[:-3] + "ows", service="WFS", version="1.0.0", request="GetFeature",
                       typeName=sc["layers"], outputFormat="application/json",
                       viewparams=vp, cql_filter=f"gis='{gis}'").json()["features"]
        require(len(features) == 1, "Expected one polygon for " + gis)
        feature = features[0]
        require(feature["properties"][field] == value, "WFS mismatch for " + gis)
        point = shape(feature["geometry"]).representative_point()
        x, y, d = point.x, point.y, 0.00001
        png = get(url, service="WMS", request="GetMap", version="1.1.1",
                  layers=sc["layers"], styles=sc["styles"], srs="EPSG:4326",
                  bbox=",".join(map(str, (x-d, y-d, x+d, y+d))), width=33, height=33,
                  format="image/png", transparent="true", viewparams=vp)
        rgba = Image.open(io.BytesIO(png.content)).convert("RGBA").getpixel((16, 16))
        index = bisect.bisect_left(sc["levels"], value)
        require(index == 9 and len(sc["levels"]) == 10, "Unexpected class for " + gis)
        rgb = bytes.fromhex(sc["colors"][index].lstrip("#"))
        require(rgba[3] > 200 and max(abs(a-b) for a, b in zip(rgba, rgb)) <= 2,
                "WMS colour mismatch for " + gis)
        print(line, gis, date, field, value, "WFS matches, WMS class 10")


if __name__ == "__main__":
    main()
