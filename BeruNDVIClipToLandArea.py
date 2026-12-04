import os
import re
import processing

from qgis.core import (
    QgsProject,
    QgsRasterLayer,
    QgsRasterShader,
    QgsColorRampShader,
    QgsSingleBandPseudoColorRenderer
)

from PyQt5.QtGui import QColor


# =====================================================
# STEP 1: USER SETTINGS
# =====================================================
output_folder = r"C:/Users/Ethan/Desktop/AtollResearch/Beru/NDVI/Clipped NDVI/Output"
mask_layer_name = "Beru Land Area Dissolved"

# Example layer name: ndvi_20230101
ndvi_pattern = re.compile(r'^ndvi_(\d{8})$')


# =====================================================
# STEP 2: NDVI STYLE FUNCTION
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
# STEP 3: PREP
# =====================================================
os.makedirs(output_folder, exist_ok=True)

mask_layer = QgsProject.instance().mapLayersByName(mask_layer_name)[0]


# =====================================================
# STEP 4: PROCESS NDVI RASTERS
# =====================================================
for layer in QgsProject.instance().mapLayers().values():

    if isinstance(layer, QgsRasterLayer):
        match = ndvi_pattern.match(layer.name())

        if match:
            date_str = match.group(1)

            output_path = os.path.join(
                output_folder,
                f"clipped_ndvi_{date_str}.tif"
            )

            # Run clip
            processing.run(
                "gdal:cliprasterbymasklayer",
                {
                    'INPUT': layer.source(),
                    'MASK': mask_layer,
                    'SOURCE_CRS': None,
                    'TARGET_CRS': None,
                    'NODATA': -9999,
                    'ALPHA_BAND': False,
                    'CROP_TO_CUTLINE': True,
                    'KEEP_RESOLUTION': True,
                    'SET_RESOLUTION': False,
                    'X_RESOLUTION': None,
                    'Y_RESOLUTION': None,
                    'MULTITHREADING': True,
                    'OPTIONS': '',
                    'DATA_TYPE': 0,
                    'EXTRA': '',
                    'OUTPUT': output_path
                }
            )

            # Load clipped raster
            clipped_layer = QgsRasterLayer(
                output_path,
                f"clipped_ndvi_{date_str}"
            )

            if clipped_layer.isValid():
                QgsProject.instance().addMapLayer(clipped_layer)

                # Apply NDVI style
                style_ndvi_layer(clipped_layer)

                print(f"Loaded and styled: clipped_ndvi_{date_str}")
            else:
                print(f"Failed to load: clipped_ndvi_{date_str}")


print("All NDVI rasters clipped, loaded, and styled.")
