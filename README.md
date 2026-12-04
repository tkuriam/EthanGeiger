1. BBMaskNDVI.py
  This is a QGIS raster processing script. It takes existing clipped NDVI
  (Normalized Difference Vegetation Index) rasters and applies a mask to filter
  out low values. Specifically, it uses the Raster Calculator to remove any
  pixels with an NDVI value below 0.15 (setting them to "NoData"). It then saves
  the masked outputs as new .tif files and automatically applies a custom green
  color ramp for visualization.

  2. BeruFullTimeSeriesRawValuesCorrelationScript.py
  This is a statistical analysis script that runs independently of QGIS using
  libraries like pandas, scipy, and openpyxl. It analyzes the relationship
  between ENSO (El Niño-Southern Oscillation) temperature anomalies and the NDVI
  values on the Beru atoll. 
   * It tests time lags from 0 to 12 months.
   * It interpolates the ENSO data to match the specific dates of the satellite
     imagery.
   * It calculates the Pearson correlation coefficient, R-squared, T-statistic,
     and P-value for each time lag.
   * It exports the results to a detailed Excel workbook, complete with
     scatterplot charts mapping the correlation for each monthly lag.

  3. BeruGeneralLandAreaStatistics.py
  This QGIS spatial analysis script calculates "Zonal Statistics" for the entire
  land area of the Beru atoll. It loops through all loaded NDVI rasters and
  calculates summary statistics (sum, mean, median, standard deviation, minimum,
  and maximum) for the pixels falling within the "Beru Land Area Dissolved"
  polygon. The results are collected across all dates and exported to a single
  Excel file.

  4. BeruNDVIClipToLandArea.py
  This QGIS geoprocessing script automates the clipping of large NDVI rasters
  down to just the landmass of the atoll. It uses the gdal:cliprasterbymasklayer
  algorithm to crop the rasters based on the "Beru Land Area Dissolved" polygon
  mask. It then loads the newly clipped rasters back into the QGIS map and
  applies the standard green color ramp.

  5. BeruNDVIStatisticsDEMMultipleBins.py
  Similar to the general statistics script, this QGIS spatial analysis script
  calculates Zonal Statistics, but broken down by elevation. It uses a vector
  layer ("BeruDEM Multiple Bins Dissolved") that categorizes the island into
  different elevation bins. It calculates the NDVI stats for each elevation
  level across all dates and exports an Excel file where every elevation bin
  gets its own dedicated worksheet.

  6. BeruNDVIStatisticsDistanceToCoast.py
  This is another variation of the QGIS Zonal Statistics script, this time
  analyzing the data based on distance from the shoreline. It uses a vector
  layer containing concentric rings ("Beru Distance to Coast Dissolved"). It
  iterates through each distance ring, calculates the NDVI statistics across all
  dates, and exports the data to an Excel file with one sheet per distance ring.

  7. BeruPullingTifsToNDVI.py
  This is an end-to-end QGIS data preparation script for raw PlanetScope
  satellite imagery. 
   * Step 1: It scans a directory tree to find and load raw PlanetScope surface
     reflectance .tif files.
   * Step 2: It merges multiple satellite tiles taken on the same date into a
     single, cohesive raster using gdal:merge.
   * Step 3 & 4: It uses the Raster Calculator to compute the actual NDVI
     formula (NIR - Red) / (NIR + Red) using bands 4 and 3 of the merged
     satellite images. Finally, it styles the new NDVI layers with a green color
     ramp.
