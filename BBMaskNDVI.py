import os
import re

from qgis.core import (
    QgsProject,
    QgsRasterLayer,
    QgsRasterShader,
    QgsColorRampShader,
    QgsSingleBandPseudoColorRenderer
)

from qgis import processing
from PyQt5.QtGui import QColor


# =====================================================
# STEP 1: USER SETTINGS
# =====================================================

output_folder = (
    r"C:/Users/Ethan/Desktop/AtollResearch/"
    r"Tarawa/Betio and Bauriki/Masked NDVI/Output"
)

# Example layer name:
# clipped_ndvi_20181201
clipped_pattern = re.compile(
    r'^clipped_ndvi_(\d{8})$'
)


# =====================================================
# STEP 2: NDVI STYLE FUNCTION
# =====================================================

def style_ndvi_layer(layer):

    ramp = QgsColorRampShader()

    ramp.setColorRampType(
        QgsColorRampShader.Interpolated
    )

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
        QgsColorRampShader.ColorRampItem(
            value,
            QColor(color),
            str(value)
        )

        for value, color in greens
    ])

    shader = QgsRasterShader()

    shader.setRasterShaderFunction(
        ramp
    )

    renderer = QgsSingleBandPseudoColorRenderer(
        layer.dataProvider(),
        1,
        shader
    )

    layer.setRenderer(renderer)

    layer.triggerRepaint()


# =====================================================
# STEP 3: PREP
# =====================================================

os.makedirs(
    output_folder,
    exist_ok=True
)

print(
    "=== Starting NDVI masking ==="
)


# Make a list first so newly-created masked layers
# are not processed during the same loop

layers = list(
    QgsProject.instance().mapLayers().values()
)


# =====================================================
# STEP 4: PROCESS CLIPPED NDVI RASTERS
# =====================================================

for layer in layers:

    if not isinstance(
        layer,
        QgsRasterLayer
    ):
        continue


    match = clipped_pattern.match(
        layer.name()
    )


    if not match:
        continue


    date_str = match.group(1)


    print(
        f"Masking clipped_ndvi_{date_str}..."
    )


    # =================================================
    # OUTPUT PATH
    # =================================================

    output_path = os.path.join(
        output_folder,
        f"masked_ndvi_{date_str}.tif"
    )


    # =================================================
    # OVERWRITE EXISTING OUTPUT
    # =================================================

    if os.path.exists(
        output_path
    ):

        os.remove(
            output_path
        )


    # =================================================
    # MASK NDVI VALUES BELOW 0.15
    # =================================================

    processing.run(
        "qgis:rastercalculator",
        {
            'EXPRESSION': (
                f'if('
                f'"clipped_ndvi_{date_str}@1" >= 0.15, '
                f'"clipped_ndvi_{date_str}@1", '
                f'0/0'
                f')'
            ),

            'LAYERS': [
                layer
            ],

            'EXTENT': layer.extent(),

            'CRS': layer.crs().authid(),

            'OUTPUT': output_path
        }
    )


    # =================================================
    # LOAD MASKED RASTER
    # =================================================

    masked_layer = QgsRasterLayer(
        output_path,
        f"masked_ndvi_{date_str}"
    )


    if masked_layer.isValid():

        QgsProject.instance().addMapLayer(
            masked_layer
        )


        # Apply same green NDVI color ramp
        style_ndvi_layer(
            masked_layer
        )


        print(
            f"Loaded and styled: "
            f"masked_ndvi_{date_str}"
        )


    else:

        print(
            f"Failed to load: "
            f"masked_ndvi_{date_str}"
        )


print(
    "\n=== All NDVI rasters masked and styled successfully ==="
)