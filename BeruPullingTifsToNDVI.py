import os
import re
from qgis.core import (
    QgsRasterLayer,
    QgsProject,
    QgsColorRampShader,
    QgsRasterShader,
    QgsSingleBandPseudoColorRenderer
)
from qgis import processing
from qgis.PyQt.QtGui import QColor

# =====================================================
# CONFIGURATION
# =====================================================
root_dir = r"C:/Users/Ethan/Desktop/AtollResearch/Beru/Tifs"
base_path = r"C:/Users/Ethan/Desktop/AtollResearch/Beru/NDVI/Merged and NDVI Layers/Output"

# =====================================================
# STEP 1: LOAD PLANETSCOPE ANALYTICMS_SR RASTERS
# =====================================================
print("=== Loading PlanetScope rasters ===")

for folder_name in os.listdir(root_dir):
    folder_path = os.path.join(root_dir, folder_name)
    if not os.path.isdir(folder_path):
        continue

    ps_scene_path = os.path.join(folder_path, "PSScene")
    if not os.path.exists(ps_scene_path):
        continue

    for file_name in os.listdir(ps_scene_path):
        if file_name.endswith(".tif") and "_AnalyticMS_SR_" in file_name:
            full_path = os.path.join(ps_scene_path, file_name)
            raster_layer = QgsRasterLayer(full_path, file_name)

            if raster_layer.isValid():
                QgsProject.instance().addMapLayer(raster_layer)
                print(f"Loaded: {file_name}")
            else:
                print(f"Failed to load: {file_name}")

print("All matching rasters loaded.\n")

# =====================================================
# STEP 2: MERGE RASTERS BY DATE
# =====================================================
print("=== Merging rasters by date ===")

layers = QgsProject.instance().mapLayers().values()
layers_by_date = {}
date_pattern = re.compile(r'^(\d{8})')

for layer in layers:
    if not isinstance(layer, QgsRasterLayer):
        continue

    match = date_pattern.match(layer.name())
    if match:
        date = match.group(1)
        layers_by_date.setdefault(date, []).append(layer)

for date, layer_list in layers_by_date.items():
    print(f"Merging rasters for date: {date}")

    output_merge_path = os.path.join(base_path, f"Beru{date}Planet.tif")

    if os.path.exists(output_merge_path):
        os.remove(output_merge_path)

    params = {
        'INPUT': [layer.source() for layer in layer_list],
        'PCT': False,
        'SEPARATE': False,
        'NODATA_INPUT': None,
        'NODATA_OUTPUT': None,
        'DATA_TYPE': 5,  # Float32
        'OUTPUT': output_merge_path
    }

    result = processing.run("gdal:merge", params)

    merged_layer = QgsRasterLayer(result['OUTPUT'], f"Beru{date}Planet")
    if merged_layer.isValid():
        QgsProject.instance().addMapLayer(merged_layer)
        print(f"Added merged layer: Beru{date}Planet")
    else:
        print(f"Failed to load merged layer for {date}")

print("All merges completed.\n")

# =====================================================
# STEP 3: NDVI STYLE FUNCTION
# =====================================================
def style_ndvi_layer(layer):
    ramp = QgsColorRampShader()
    ramp.setColorRampType(QgsColorRampShader.Interpolated)
    ramp.setMinimumValue(0.0)
    ramp.setMaximumValue(1.0)

    greens = [
        (0.00, "#f7fcf5"),
        (0.12, "#e5f5e0"),
        (0.25, "#c7e9c0"),
        (0.37, "#a1d99b"),
        (0.50, "#74c476"),
        (0.62, "#41ab5d"),
        (0.75, "#238b45"),
        (0.87, "#006d2c"),
        (1.00, "#00441b"),
    ]

    ramp.setColorRampItemList([
        QgsColorRampShader.ColorRampItem(value, QColor(color), str(value))
        for value, color in greens
    ])

    shader = QgsRasterShader()
    shader.setRasterShaderFunction(ramp)

    renderer = QgsSingleBandPseudoColorRenderer(
        layer.dataProvider(), 1, shader
    )

    layer.setRenderer(renderer)
    layer.triggerRepaint()

# =====================================================
# STEP 4: CALCULATE NDVI FOR ALL MERGED RASTERS
# =====================================================
print("=== Calculating NDVI ===")

merged_layers = QgsProject.instance().mapLayers().values()
merged_pattern = re.compile(r'^Beru(\d{8})Planet$')

for layer in merged_layers:
    if not isinstance(layer, QgsRasterLayer):
        continue

    match = merged_pattern.match(layer.name())
    if not match:
        continue

    date = match.group(1)
    print(f"Computing NDVI for {date}")

    ndvi_path = os.path.join(base_path, f"ndvi_{date}.tif")

    # Overwrite existing NDVI
    if os.path.exists(ndvi_path):
        os.remove(ndvi_path)

    processing.run("qgis:rastercalculator", {
        'EXPRESSION': (
            f'(("Beru{date}Planet@4" / 10000) - ("Beru{date}Planet@3" / 10000)) / '
            f'(("Beru{date}Planet@4" / 10000) + ("Beru{date}Planet@3" / 10000))'
        ),
        'LAYERS': [layer],
        'EXTENT': layer.extent(),
        'CRS': layer.crs().authid(),
        'OUTPUT': ndvi_path
    })

    ndvi_layer = QgsRasterLayer(ndvi_path, f"ndvi_{date}")
    if ndvi_layer.isValid():
        QgsProject.instance().addMapLayer(ndvi_layer)
        style_ndvi_layer(ndvi_layer)
    else:
        print(f"Failed to load NDVI for {date}")

print("\n=== NDVI processing complete ===")
