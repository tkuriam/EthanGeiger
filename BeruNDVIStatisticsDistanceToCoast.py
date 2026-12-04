import os
import re
from qgis.core import QgsProject, QgsVectorLayer
import processing
import pandas as pd

# =========================================================
# USER SETTINGS
# =========================================================

zone_layer_name = "Beru Distance to Coast Dissolved"
ring_field = "Distance to Coast"   # <-- CHANGE IF NEEDED

output_folder = r"C:/Users/Ethan/Desktop/AtollResearch/Beru/NDVI/Distance To Coast/Zonal Statistics"
excel_path = os.path.join(output_folder, "NDVIBeruDistanceToCoast.xlsx")

ndvi_pattern = re.compile(r"^clipped_ndvi_\d{8}$")

stat_fields = ["sum", "mean", "median", "stdev", "min", "max"]

os.makedirs(output_folder, exist_ok=True)

# =========================================================
# LOAD ZONE LAYER
# =========================================================

layers = QgsProject.instance().mapLayersByName(zone_layer_name)
if not layers:
    raise Exception(f"Layer '{zone_layer_name}' not found")

zone_layer = layers[0]

# =========================================================
# GET UNIQUE RING VALUES
# =========================================================

ring_values = sorted(
    {f[ring_field] for f in zone_layer.getFeatures()}
)

# =========================================================
# PROCESS ONE RING FOR ONE RASTER
# =========================================================

def process_ring_for_raster(ring_value, raster_layer):
    date_str = raster_layer.name().replace("clipped_ndvi_", "")
    date_fmt = f"{date_str[4:6]}-{date_str[6:8]}-{date_str[2:4]}"

    expr = f"\"{ring_field}\" = '{ring_value}'"

    safe_ring = str(ring_value).replace("–", "_").replace(">", "gt").replace(" ", "")
    output_path = os.path.join(
        output_folder, f"stats_{safe_ring}_{date_str}.gpkg"
    )

    processing.run("native:extractbyexpression", {
        "INPUT": zone_layer,
        "EXPRESSION": expr,
        "OUTPUT": output_path
    })

    processing.run("native:zonalstatistics", {
        "INPUT_VECTOR": output_path,
        "INPUT_RASTER": raster_layer.source(),
        "RASTER_BAND": 1,
        "COLUMN_PREFIX": "_",
        "STATISTICS": [1, 2, 3, 4, 5, 6]
    })

    layer = QgsVectorLayer(output_path, "stats", "ogr")
    provider = layer.dataProvider()

    for field in layer.fields():
        if field.name().startswith("_"):
            idx = layer.fields().indexFromName(field.name())
            provider.renameAttributes({idx: field.name()[1:]})
    layer.updateFields()

    rows = []
    for feature in layer.getFeatures():
        row = {"date": date_fmt}
        for stat in stat_fields:
            row[stat] = feature[stat]
        rows.append(row)

    return pd.DataFrame(rows)

# =========================================================
# PROCESS ALL NDVI RASTERS
# =========================================================

all_layers = QgsProject.instance().mapLayers().values()
ndvi_layers = [l for l in all_layers if ndvi_pattern.match(l.name())]

combined = {ring: pd.DataFrame() for ring in ring_values}

for raster_layer in ndvi_layers:
    print(f"Processing {raster_layer.name()}...")
    for ring in ring_values:
        df = process_ring_for_raster(ring, raster_layer)
        combined[ring] = pd.concat(
            [combined[ring], df],
            ignore_index=True
        )

# =========================================================
# EXPORT TO EXCEL (ONE SHEET PER RING)
# =========================================================

with pd.ExcelWriter(excel_path, engine="xlsxwriter") as writer:
    for ring, df in combined.items():
        sheet_name = str(ring)[:31]
        df.to_excel(writer, sheet_name=sheet_name, index=False)
        print(f"✅ Sheet written: {sheet_name}")

print(f"\n🎉 Zonal statistics complete!")
print(f"Excel file created at:\n{excel_path}")
