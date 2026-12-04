import os
import re
from qgis.core import QgsProject, QgsVectorLayer
import processing
import pandas as pd

# === USER SETTINGS ===
bins_layer_name = "BeruDEM Multiple Bins Dissolved"  # your dissolved bins layer
output_folder = r"C:/Users/Ethan/Desktop/AtollResearch/Beru/NDVI/DEM Reprojections/Zonal Statistics"
excel_path = os.path.join(output_folder, "NDVIBeruDEMMultipleBins.xlsx")

os.makedirs(output_folder, exist_ok=True)

ndvi_pattern = re.compile(r"^clipped_ndvi_\d{8}$")
stat_fields = ["sum", "mean", "median", "stdev", "min", "max"]

# === Load bins layer ===
bins_layers = QgsProject.instance().mapLayersByName(bins_layer_name)
if not bins_layers:
    raise Exception(f"Layer '{bins_layer_name}' not found in the QGIS project")
bins_layer = bins_layers[0]

# === Function to process bins for one NDVI raster ===
def process_bins_for_raster(vector_layer, raster_layer):
    date_str = raster_layer.name().replace("clipped_ndvi_", "")
    output_path = os.path.join(output_folder, f"mult_stats_bins_{date_str}.shp")

    # Copy the vector layer
    processing.run("native:savefeatures", {"INPUT": vector_layer, "OUTPUT": output_path})

    # Compute zonal statistics
    processing.run("native:zonalstatistics", {
        "INPUT_VECTOR": output_path,
        "INPUT_RASTER": raster_layer.source(),
        "RASTER_BAND": 1,
        "COLUMN_PREFIX": "_",
        "STATISTICS": [1, 2, 3, 4, 5, 6]
    })

    # Rename fields to remove leading underscore
    added_layer = QgsVectorLayer(output_path, f"mult_stats_bins_{date_str}", "ogr")
    if added_layer.isValid():
        provider = added_layer.dataProvider()
        for field in added_layer.fields():
            name = field.name()
            if name.startswith("_"):
                idx = added_layer.fields().indexFromName(name)
                provider.renameAttributes({idx: name[1:]})
        added_layer.updateFields()
    else:
        print(f"⚠️ Failed to load {output_path}")

    # Build DataFrame for each Elevation bin
    df_per_bin = {}
    for feature in added_layer.getFeatures():
        elevation_label = feature["Elevation"]  # use your existing field
        if elevation_label not in df_per_bin:
            df_per_bin[elevation_label] = pd.DataFrame()
        row = {"date": f"{date_str[4:6]}-{date_str[6:8]}-{date_str[2:4]}"}
        for stat in stat_fields:
            row[stat] = feature[stat]
        df_per_bin[elevation_label] = pd.concat([df_per_bin[elevation_label], pd.DataFrame([row])], ignore_index=True)

    return df_per_bin

# === Process all NDVI rasters ===
all_layers = QgsProject.instance().mapLayers().values()
ndvi_layers = [layer for layer in all_layers if ndvi_pattern.match(layer.name())]

combined_data = {}
for raster_layer in ndvi_layers:
    print(f"Processing {raster_layer.name()}...")
    df_per_bin = process_bins_for_raster(bins_layer, raster_layer)
    for label, df in df_per_bin.items():
        if label not in combined_data:
            combined_data[label] = pd.DataFrame()
        combined_data[label] = pd.concat([combined_data[label], df], ignore_index=True)

# === Export to Excel with one sheet per Elevation bin ===
with pd.ExcelWriter(excel_path, engine="xlsxwriter") as writer:
    for label, df in sorted(combined_data.items()):
        df.to_excel(writer, sheet_name=label, index=False)
        print(f"✅ {label} written to sheet '{label}'")

print(f"\n🎉 All zonal statistics completed. Excel file created at: {excel_path}")
