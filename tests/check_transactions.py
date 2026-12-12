"""Run the normal importer against isolated tables in a local PostGIS test database."""
import argparse
import os
import shutil
import sys
import tempfile
import unittest
import uuid
from contextlib import closing
from pathlib import Path

import psycopg2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import swat_vector_time_pipeline as pipeline


class TransactionCheck(unittest.TestCase):
    def test_existing_task_survives_failures(self):
        db = dict(host="127.0.0.1", port=os.environ.get("PGPORT", "5432"),
                  user=os.environ["PGUSER"], database=os.environ["PGDATABASE"],
                  password=os.getenv("PGPASSWORD", ""))
        schema = "swat_test_" + uuid.uuid4().hex
        aoi = schema + ".polygons"
        hru = schema + ".records"
        example = ROOT / "example"
        args = argparse.Namespace(init_db=False, schema_sql=None, skip_import=False,
                                  skip_geoserver=True)
        with tempfile.TemporaryDirectory() as folder, closing(pipeline.pg_connect(db)) as conn:
            conn.autocommit = True
            cur = conn.cursor()
            cur.execute("SELECT postgis_version()")
            cur.execute(f"CREATE SCHEMA {schema}")
            self.addCleanup(self.drop_schema, db, schema)
            cur.execute(f"""CREATE TABLE {aoi} (
                task_name text, hru_gis text, properties jsonb, geom geometry, source_file text)""")
            cur.execute(f"""CREATE TABLE {hru} (
                task_name text, gis text, sim_time date, syld double precision)""")
            cfg = dict(database=db, initialize_schema=False,
                       task=dict(name="check", swat_dir=folder,
                                 aoi_shapefile=example / "geometry" / "fullhru.shp"),
                       publish=dict(aoi_table=aoi, hru_table=hru))
            shutil.copy(example / "file.cio", folder)
            source = Path(folder) / "output.hru"
            # One complete year: twelve monthly blocks and the annual summary.
            with (example / "output.hru").open() as stream, source.open("w") as dest:
                for _ in range(9 + 13 * 364):
                    dest.write(next(stream))
            pipeline.run_pipeline(cfg, args)

            def snapshot():
                rows = []
                for table in (aoi, hru):
                    cur.execute(f"SELECT xmin::text, t::text FROM {table} t ORDER BY 2")
                    rows.append(cur.fetchall())
                return rows

            before = snapshot()
            self.assertEqual([len(table) for table in before], [364, 4732])
            saved = source.rename(source.with_suffix(".saved"))
            with self.assertRaisesRegex(FileNotFoundError, "output.hru"):
                pipeline.run_pipeline(cfg, args)
            self.assertTrue(before == snapshot(), "Missing input changed existing rows")
            saved.rename(source)
            # NOT VALID retains existing rows but rejects every new record.
            cur.execute(f"ALTER TABLE {hru} ADD CONSTRAINT reject_insert CHECK (false) NOT VALID")
            with self.assertRaises(psycopg2.errors.CheckViolation) as error:
                pipeline.run_pipeline(cfg, args)
            self.assertEqual(error.exception.diag.constraint_name, "reject_insert")
            self.assertTrue(before == snapshot(), "Failed insert changed existing rows")

    @staticmethod
    def drop_schema(db, schema):
        with closing(pipeline.pg_connect(db)) as conn:
            conn.autocommit = True
            with conn.cursor() as cur:
                cur.execute(f"DROP SCHEMA {schema} CASCADE")


if __name__ == "__main__":
    unittest.main()
