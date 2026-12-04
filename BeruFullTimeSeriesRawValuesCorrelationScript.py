from pathlib import Path
import pandas as pd
import numpy as np
from scipy.stats import pearsonr, t
from openpyxl import load_workbook
from openpyxl.styles import Font, Border, PatternFill
from openpyxl.chart import ScatterChart, Series, Reference
from openpyxl.chart.trendline import Trendline


# ============================================================
# FILE LOCATIONS
# ============================================================

input_file = (
    Path.home()
    / "Desktop"
    / "AtollResearch"
    / "Correlations"
    / "Full Time Series Raw Values"
    / "Full Time Series Raw Values Reference Sheet.xlsx"
)

output_file = (
    Path.home()
    / "Desktop"
    / "AtollResearch"
    / "Correlations"
    / "Full Time Series Raw Values"
    / "Beru Full Time Series Raw Values Correlations.xlsx"
)


# ============================================================
# READ EXCEL FILE
# ============================================================

# Row 2 contains the actual column headers

df = pd.read_excel(input_file, header=1)


# ============================================================
# GET DATA
# ============================================================

enso_dates = pd.to_numeric(
    df["nino julian"],
    errors="coerce"
)

enso_values = pd.to_numeric(
    df["nino values"],
    errors="coerce"
)

ndvi_dates = pd.to_numeric(
    df["Beru ndvi Julian"],
    errors="coerce"
)

ndvi_values = pd.to_numeric(
    df["Beru ndvi values"],
    errors="coerce"
)


# ============================================================
# REMOVE EMPTY ENSO ROWS
# ============================================================

enso_mask = enso_dates.notna() & enso_values.notna()

enso_dates = enso_dates[enso_mask].to_numpy()
enso_values = enso_values[enso_mask].to_numpy()


# ============================================================
# REMOVE EMPTY NDVI ROWS
# ============================================================

ndvi_mask = ndvi_dates.notna() & ndvi_values.notna()

ndvi_dates = ndvi_dates[ndvi_mask].to_numpy()
ndvi_values = ndvi_values[ndvi_mask].to_numpy()


# ============================================================
# SORT ENSO DATA CHRONOLOGICALLY
# ============================================================

sort_order = np.argsort(enso_dates)

enso_dates = enso_dates[sort_order]
enso_values = enso_values[sort_order]


# ============================================================
# CREATE / LOAD OUTPUT WORKBOOK
# ============================================================

if output_file.exists():

    workbook = load_workbook(output_file)

else:

    workbook = None


# ============================================================
# CREATE EACH LAG
# ============================================================

for lag in range(13):

    print()
    print("============================================")
    print(f"BERU — {lag} MONTH LAG")
    print("============================================")


    # ========================================================
    # CALCULATE SHIFTED INTERPOLATION DATES
    # ========================================================

    # One year = 12 months

    interpolation_dates = ndvi_dates - (lag / 12)


    # ========================================================
    # KEEP ONLY DATES WITHIN ENSO RANGE
    # ========================================================

    valid_dates = (
        (interpolation_dates >= enso_dates.min()) &
        (interpolation_dates <= enso_dates.max())
    )

    lag_ndvi_dates = ndvi_dates[valid_dates]

    lag_ndvi_values = ndvi_values[valid_dates]

    lag_interpolation_dates = interpolation_dates[valid_dates]


    # ========================================================
    # INTERPOLATE ENSO ONTO SHIFTED NDVI DATES
    # ========================================================

    interpolated_enso = np.interp(
        lag_interpolation_dates,
        enso_dates,
        enso_values
    )


    # ========================================================
    # PEARSON CORRELATION
    # ========================================================

    pearson_coefficient, scipy_p = pearsonr(
        lag_ndvi_values,
        interpolated_enso
    )

    count = len(lag_ndvi_values)


    # ========================================================
    # R-SQUARED
    # ========================================================

    r_squared = pearson_coefficient ** 2


    # ========================================================
    # T STATISTIC
    # ========================================================

    t_statistic = pearson_coefficient * np.sqrt(
        (count - 2) /
        (1 - pearson_coefficient ** 2)
    )


    # ========================================================
    # P VALUE
    # ========================================================

    p_value = 2 * t.sf(
        abs(t_statistic),
        count - 2
    )


    # ========================================================
    # PRINT RESULTS
    # ========================================================

    print(f"Observations: {count}")
    print(f"Pearson coefficient: {pearson_coefficient:.6f}")
    print(f"R²: {r_squared:.6f}")
    print(f"T statistic: {t_statistic:.6f}")
    print(f"P value: {p_value:.6f}")

    print(
        f"First usable NDVI date: "
        f"{lag_ndvi_dates[0]:.5f}"
    )

    print(
        f"Last usable NDVI date: "
        f"{lag_ndvi_dates[-1]:.5f}"
    )

    print(
        f"Last interpolation date: "
        f"{lag_interpolation_dates[-1]:.5f}"
    )


    # ========================================================
    # CREATE ENSO OUTPUT
    # ========================================================

    enso_output = pd.DataFrame({
        "nino julian": enso_dates,
        "nino values": enso_values
    })


    # ========================================================
    # CREATE BERU OUTPUT
    # ========================================================

    beru_output = pd.DataFrame({

        "Beru ndvi Julian":
            lag_ndvi_dates,

        "Beru ndvi values":
            lag_ndvi_values,

        "Interpolated nino Julian":
            lag_interpolation_dates,

        "Interpolated nino values":
            interpolated_enso
    })


    # ========================================================
    # ADD STATISTICS
    # ========================================================

    beru_output["pearson coefficient"] = np.nan

    beru_output["count"] = np.nan

    beru_output["t statistic"] = np.nan

    beru_output["p value"] = np.nan


    # Put statistics in first data row

    beru_output.loc[
        0,
        "pearson coefficient"
    ] = pearson_coefficient

    beru_output.loc[
        0,
        "count"
    ] = count

    beru_output.loc[
        0,
        "t statistic"
    ] = t_statistic

    beru_output.loc[
        0,
        "p value"
    ] = p_value


    # ========================================================
    # MAKE BOTH SECTIONS SAME LENGTH
    # ========================================================

    max_rows = max(
        len(enso_output),
        len(beru_output)
    )

    enso_output = enso_output.reindex(
        range(max_rows)
    )

    beru_output = beru_output.reindex(
        range(max_rows)
    )


    # ========================================================
    # BLANK COLUMN C
    # ========================================================

    blank_column = pd.DataFrame(
        {"": [""] * max_rows}
    )


    # ========================================================
    # COMBINE EVERYTHING
    # ========================================================

    final_output = pd.concat(
        [
            enso_output,
            blank_column,
            beru_output
        ],
        axis=1
    )


    # ========================================================
    # SHEET NAME
    # ========================================================

    sheet_name = f"{lag} Month Lag"


    # ========================================================
    # REMOVE EXISTING SHEET IF PRESENT
    # ========================================================

    if workbook is not None:

        if sheet_name in workbook.sheetnames:

            del workbook[sheet_name]


    # ========================================================
    # WRITE SHEET
    # ========================================================

    if workbook is None:

        # Create workbook for the first lag

        with pd.ExcelWriter(
            output_file,
            engine="openpyxl"
        ) as writer:

            final_output.to_excel(
                writer,
                sheet_name=sheet_name,
                startrow=1,
                index=False
            )

            worksheet = writer.sheets[sheet_name]

            worksheet["A1"] = "ENSO"

            worksheet["D1"] = sheet_name

        workbook = load_workbook(output_file)

    else:

        # Add sheet to existing workbook

        worksheet = workbook.create_sheet(
            sheet_name
        )

        # Row 2 = column headers

        for col_num, column_name in enumerate(
            final_output.columns,
            start=1
        ):

            worksheet.cell(
                row=2,
                column=col_num,
                value=column_name
            )

        # Rows 3 onward = data

        for row_num, row in enumerate(
            final_output.itertuples(index=False),
            start=3
        ):

            for col_num, value in enumerate(
                row,
                start=1
            ):

                # Convert NaN to blank Excel cells

                if pd.isna(value):

                    value = None

                worksheet.cell(
                    row=row_num,
                    column=col_num,
                    value=value
                )

        # Section headers

        worksheet["A1"] = "ENSO"

        worksheet["D1"] = sheet_name


    # ========================================================
    # REMOVE UNNECESSARY FORMATTING FROM ROW 2
    # ========================================================

    for cell in worksheet[2]:

        # Remove bold

        cell.font = Font(
            name=cell.font.name,
            size=cell.font.size,
            italic=cell.font.italic,
            underline=cell.font.underline,
            strike=cell.font.strike
        )

        # Remove borders

        cell.border = Border()

        # Remove fill

        cell.fill = PatternFill(
            fill_type=None
        )


    # ========================================================
    # CREATE SCATTER CHART
    # ========================================================

    chart = ScatterChart()

    chart.title = (
        f"Beru — Interpolated Temperature Anomaly vs. Mean NDVI "
        f"({lag} Month Lag)"
    )

    chart.style = 13

    chart.x_axis.title = "Interpolated Temperature Anomaly"

    chart.y_axis.title = "NDVI Value"

    chart.height = 12

    chart.width = 20


    # ========================================================
    # CHART DATA
    # ========================================================

    # Data begin on row 3

    first_data_row = 3

    last_data_row = 2 + len(lag_ndvi_values)


    # Column G = Interpolated nino values
    #
    # A = nino julian
    # B = nino values
    # C = blank
    # D = Beru ndvi Julian
    # E = Beru ndvi values
    # F = Interpolated nino Julian
    # G = Interpolated nino values

    x_values = Reference(
        worksheet,
        min_col=7,
        min_row=first_data_row,
        max_row=last_data_row
    )


    # Column E = Beru ndvi values

    y_values = Reference(
        worksheet,
        min_col=5,
        min_row=first_data_row,
        max_row=last_data_row
    )


    # ========================================================
    # CREATE SCATTER SERIES
    # ========================================================

    series = Series(
        y_values,
        x_values
    )


    # ========================================================
    # FORMAT OBSERVATIONS AS POINTS ONLY
    # ========================================================

    series.marker.symbol = "circle"

    series.marker.size = 6

    # Make all points the same color

    series.marker.graphicalProperties.solidFill = "4472C4"

    series.marker.graphicalProperties.line.solidFill = "4472C4"

    # Remove connecting line

    series.graphicalProperties.line.noFill = True


    # ========================================================
    # ADD LINEAR TRENDLINE
    # ========================================================

    series.trendline = Trendline(
        trendlineType="linear",
        dispEq=True,
        dispRSqr=True
    )


    # Add series to chart

    chart.series.append(series)


    # Remove legend

    chart.legend = None


    # ========================================================
    # ADD CHART TO WORKSHEET
    # ========================================================

    worksheet.add_chart(
        chart,
        "M2"
    )


    # ========================================================
    # SAVE AFTER EACH LAG
    # ========================================================

    workbook.save(output_file)


    print(
        f"Sheet created successfully: {sheet_name}"
    )


# ============================================================
# FINAL SAVE
# ============================================================

workbook.save(output_file)

workbook.close()


# ============================================================
# FINISHED
# ============================================================

print()
print("============================================")
print("FINISHED!")
print()
print("Excel file created:")
print(output_file)
print()
print("Sheets created:")
print("0 Month Lag")
print("1 Month Lag")
print("2 Month Lag")
print("3 Month Lag")
print("4 Month Lag")
print("5 Month Lag")
print("6 Month Lag")
print("7 Month Lag")
print("8 Month Lag")
print("9 Month Lag")
print("10 Month Lag")
print("11 Month Lag")
print("12 Month Lag")
print()
print("All Beru lagged correlations completed.")
print("Scatterplots added to all sheets.")
print("============================================")
