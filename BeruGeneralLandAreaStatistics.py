import os
import re
from qgis.core import QgsProject, QgsVectorLayer
import processing
import pandas as pd

# =========================================================
# USER SETTINGS
# =========================================================
bins_layer_name = "Beru Land Area Dissolved"  # single polygon layer
output_folder = r"C:/Users/Ethan/Desktop/AtollResearch/Beru/NDVI/General Land Area Statistics/Zonal Statistics"
excel_path = os.path.join(output_folder, "BeruNDVIGeneralStatistics.xlsx")

os.makedirs(output_folder, exist_ok=True)

ndvi_pattern = re.compile(r"^clipped_ndvi_\d{8}$")
stat_fields = ["sum", "mean", "median", "stdev", "min", "max"]

# =========================================================
# LOAD LAND AREA LAYER
# =========================================================
bins_layers = QgsProject.instance().mapLayersByName(bins_layer_name)
if not bins_layers:
    raise Exception(f"Layer '{bins_layer_name}' not found in the QGIS project")
bins_layer = bins_layers[0]

# =========================================================
# FUNCTION TO COMPUTE ZONAL STATISTICS FOR ONE RASTER
# =========================================================
def compute_zonal_stats(vector_layer, raster_layer):
    date_str = raster_layer.name().replace("clipped_ndvi_", "")
    output_path = os.path.join(output_folder, f"temp_stats_{date_str}.shp")

    # Save a copy of the polygon (required by zonalstatistics)
    processing.run("native:savefeatures", {"INPUT": vector_layer, "OUTPUT": output_path})

    # Compute zonal statistics
    processing.run("native:zonalstatistics", {
        "INPUT_VECTOR": output_path,
        "INPUT_RASTER": raster_layer.source(),
        "RASTER_BAND": 1,
        "COLUMN_PREFIX": "_",
        "STATISTICS": [1, 2, 3, 4, 5, 6]  # sum, mean, median, stdev, min, max
    })

    # Load the updated polygon layer with new fields
    stats_layer = QgsVectorLayer(output_path, f"stats_{date_str}", "ogr")
    if not stats_layer.isValid():
        raise Exception(f"Failed to load stats layer: {output_path}")

    # Extract stats into a single DataFrame
    rows = []
    for feature in stats_layer.getFeatures():
        row = {"date": f"{date_str[4:6]}-{date_str[6:8]}-{date_str[2:4]}"}
        for stat in stat_fields:
            # Fields from zonal statistics have underscore prefix
            row[stat] = feature[f"_{stat}"]
        rows.append(row)

    return pd.DataFrame(rows)

# =========================================================
# PROCESS ALL NDVI RASTERS
# =========================================================
all_layers = QgsProject.instance().mapLayers().values()
ndvi_layers = [l for l in all_layers if ndvi_pattern.match(l.name())]

combined_data = pd.DataFrame()
for raster_layer in ndvi_layers:
    print(f"Processing {raster_layer.name()}...")
    df = compute_zonal_stats(bins_layer, raster_layer)
    combined_data = pd.concat([combined_data, df], ignore_index=True)

# =========================================================
# EXPORT TO EXCEL
# =========================================================
with pd.ExcelWriter(excel_path, engine="xlsxwriter") as writer:
    combined_data.to_excel(writer, sheet_name="Beru Land Area", index=False)
    print(f"✅ Excel sheet written: Beru Land Area")

print(f"\n🎉 Zonal statistics complete! Excel file created at:\n{excel_path}")