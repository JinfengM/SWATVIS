"""Bridge the desktop worker protocol to the SWATVIS V1.1.1 publisher."""
import desktop_services as services
import swat_public as core
from swat_public import *

# The desktop GeoServer runs on a fresh local port. Refresh the managed datastore.
class LocalPublisher(services.GeoServerPublisher):
    def ensure_datastore(self, workspace, datastore, db_cfg, schema):
        return super().ensure_datastore(workspace, datastore, db_cfg, schema, True)


def available_scales(db, table, task, variable, bins, method):
    # Keep the desktop frame list for sparse periods and daily input.
    return services.simulation_config(db, table, task, variable, bins, method, True)


services.compute_levels = core.compute_levels
core.simulation_config = available_scales
core.GeoServerPublisher = LocalPublisher


def run_pipeline(cfg, args):
    # Return display settings over the desktop IPC channel instead of writing JS.
    args.skip_geoserver, import_only = True, args.skip_geoserver
    try:
        core.run_pipeline(cfg, args)
    finally:
        args.skip_geoserver = import_only
    if not import_only:
        cfg["task"]["variable_metadata"] = {
            "surq_gen": {"unit": "mm"}, "syld": {"unit": "t/ha"}, "precip": {"unit": "mm"}
        }
        return core.publish(cfg)
