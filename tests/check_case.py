"""Reproduce the worked examples from the archived SWAT2012 output offline."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import swat_vector_time_pipeline as pipeline


def main():
    folder = ROOT / "example"
    frame = pipeline.parse_hru_output(folder)
    polygons, field, *_ = pipeline.read_aoi_frame(
        {"task": {"aoi_shapefile": folder / "geometry/fullhru.shp"}})
    pipeline.validate_hru_mapping(polygons, field, frame)
    monthly = frame[frame.iprint == 0]
    september = monthly[monthly.mon == "2012-09"]
    peak = september.loc[september.surq_gen.idxmax()]
    print("September 2012 maximum SURQ_GEN (GIS, mm):", peak.gis, peak.surq_gen)
    limits = pipeline.compute_levels(monthly.surq_gen, 10, "quantile")
    print("Monthly limits:", limits)
    if (peak.gis, peak.surq_gen, limits[-2], limits[-1]) != (
            "000140007", 20.467, 19.356, 106.814):
        raise ValueError("Unexpected September runoff example")
    # Figure 5 uses one threshold computed across all monthly records.
    for date, expected in [("2012-09", (164, 1)), ("2015-09", (207, 20))]:
        runoff = monthly.loc[monthly.mon == date, "surq_gen"]
        counts = (int(runoff.eq(0).sum()), int(runoff.gt(limits[-2]).sum()))
        if len(runoff) != 364 or counts != expected:
            raise ValueError(f"Unexpected zero or highest-class count for {date}: {counts}")
        print(f"{date} SURQ_GEN: {counts[0]} zero, {counts[1]} above {limits[-2]} mm")

    annual = frame[frame.iprint == 2]
    # The two records have different SWAT period markers but share a date in SWATVIS.
    pair = frame[(frame.gis == "000170011") & (frame.sim_time.astype(str) == "2011-01-01")]
    if len(pair) != 2 or sorted(pair.iprint.tolist()) != [0, 2]:
        raise ValueError("Expected one January record and one annual record for GIS 000170011")
    january, year = pair.sort_values("iprint").syld.tolist()
    if (january, year) != (0.0, 205.246):
        raise ValueError("Unexpected January or annual sediment yield for GIS 000170011")
    print(f"GIS 000170011, 2011-01-01, SYLD (t/ha): monthly={january:.3f}, yearly={year:.3f}")

    yields = annual.pivot(index="gis", columns="sim_year", values="syld")
    if yields.shape != (364, 10) or yields.isna().any().any():
        raise ValueError("Incomplete annual coverage")
    limit = pipeline.compute_levels(annual.syld, 10, "quantile")[-2]
    period = yields.loc[:, [2012, 2013, 2014, 2015]]
    high = period.gt(limit)
    both = high[2012] & high[2015]
    every = high.all(axis=1)
    counts = tuple(int(x.sum()) for x in (high[2012], high[2015], both, every))
    print("Annual SYLD >", limit, "t/ha (2012, 2015, both, all four):", counts)
    print("GIS,2012,2013,2014,2015,years_above")
    for gis, row in period[both].sort_index().iterrows():
        print(gis, *(f"{x:.3f}" for x in row), int(high.loc[gis].sum()), sep=",")
    if limit != 9.168 or counts != (47, 44, 43, 23):
        raise ValueError("Unexpected sediment classification")


if __name__ == "__main__":
    main()
