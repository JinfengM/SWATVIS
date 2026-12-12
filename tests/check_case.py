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
    annual = frame[frame.iprint == 2]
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
