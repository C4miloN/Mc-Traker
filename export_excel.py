"""Export sessions.json to an Excel workbook with data table, calculations and dashboard."""
import json
import os
from collections import defaultdict
from datetime import datetime

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, PieChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.chart.marker import Marker
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from storage import DATA_FILE

# ---------- Styles ----------
FILL_TITLE = PatternFill("solid", fgColor="2F5496")
FILL_HEADER = PatternFill("solid", fgColor="2F5496")
FILL_STAT = PatternFill("solid", fgColor="D9E1F2")

FONT_TITLE = Font(color="FFFFFF", bold=True, size=16)
FONT_HEADER = Font(color="FFFFFF", bold=True)
FONT_SECTION = Font(color="FFFFFF", bold=True, size=11)
FONT_BOLD = Font(bold=True)
FONT_VALUE = Font(color="1F3864", bold=True, size=13)

THIN = Side(style="thin", color="8EAADB")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT = Alignment(horizontal="left", vertical="center")


def _read_data(path):
    if not os.path.exists(path):
        raise ValueError("Sessions file not found.")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _completed_sessions(data):
    sessions = []
    for s in data.get("sesiones", []):
        if s.get("fin") and s.get("duracion_minutos") is not None:
            sessions.append(s)
    sessions.sort(key=lambda s: (s.get("fecha", ""), s.get("inicio", "") or ""))
    return sessions


def _text_box(ws, start_cell, text, ncols, fill, font, height=None, centered=True):
    """Simulate a text box by merging cells with fill, border and centered text."""
    col_str = "".join(c for c in start_cell if c.isalpha())
    row = int("".join(c for c in start_cell if c.isdigit()))
    from openpyxl.utils import column_index_from_string
    col = column_index_from_string(col_str)
    end = f"{get_column_letter(col + ncols - 1)}{row}"
    ws.merge_cells(f"{start_cell}:{end}")
    c = ws.cell(row=row, column=col)
    c.value = text
    c.fill = fill
    c.font = font
    c.alignment = CENTER if centered else LEFT
    for row_cells in ws[f"{start_cell}:{end}"]:
        for cell in row_cells:
            cell.fill = fill
            cell.border = BORDER
    if height:
        ws.row_dimensions[row].height = height
    return start_cell


def _write_chart_block(ws, col, title, header1, header2, rows):
    """Write a {section title, headers, data} block in 2 columns. Returns (cat_col, val_col, last_row)."""
    ws.merge_cells(start_row=1, start_column=col, end_row=1, end_column=col + 1)
    tcell = ws.cell(row=1, column=col)
    tcell.value = title
    tcell.fill = FILL_HEADER
    tcell.font = FONT_SECTION
    tcell.alignment = CENTER
    ws.cell(row=1, column=col + 1).fill = FILL_HEADER

    hi = ws.cell(row=2, column=col, value=header1)
    hj = ws.cell(row=2, column=col + 1, value=header2)
    for h in (hi, hj):
        h.fill = FILL_HEADER
        h.font = FONT_HEADER
        h.alignment = CENTER
        h.border = BORDER

    for i, (cat, val) in enumerate(rows, start=3):
        ci = ws.cell(row=i, column=col, value=cat)
        cj = ws.cell(row=i, column=col + 1, value=val)
        ci.border = BORDER
        cj.border = BORDER
        ci.alignment = LEFT
        cj.alignment = CENTER
    return col, col + 1, 2 + len(rows)


def _style_series_color(chart, color):
    for s in chart.series:
        s.graphicalProperties.solidFill = color
        s.graphicalProperties.line.solidFill = color


def _build_barchart(ws_data, data_col, cat_col, max_row, title, x_title,
                    color, width=14.5, height=8, show_values=False):
    chart = BarChart()
    chart.type = "col"
    chart.title = title
    chart.style = 10
    chart.x_axis.title = x_title
    chart.y_axis.title = "Minutes"
    chart.width = width
    chart.height = height
    # Always show both axes and their labels
    chart.x_axis.delete = False
    chart.y_axis.delete = False
    chart.x_axis.tickLblPos = "nextTo"
    chart.y_axis.tickLblPos = "nextTo"
    data = Reference(ws_data, min_col=data_col, min_row=3, max_row=max_row)
    cats = Reference(ws_data, min_col=cat_col, min_row=3, max_row=max_row)
    chart.add_data(data, titles_from_data=False)
    chart.set_categories(cats)
    chart.legend = None
    if show_values:
        chart.dataLabels = DataLabelList()
        chart.dataLabels.showVal = True
    _style_series_color(chart, color)
    return chart


def _build_linechart(ws_data, data_col, cat_col, max_row, title, x_title,
                     color, width=14.5, height=8):
    chart = LineChart()
    chart.title = title
    chart.style = 12
    chart.x_axis.title = x_title
    chart.y_axis.title = "Minutes"
    chart.width = width
    chart.height = height
    # Always show both axes and their labels
    chart.x_axis.delete = False
    chart.y_axis.delete = False
    chart.x_axis.tickLblPos = "nextTo"
    chart.y_axis.tickLblPos = "nextTo"
    data = Reference(ws_data, min_col=data_col, min_row=3, max_row=max_row)
    cats = Reference(ws_data, min_col=cat_col, min_row=3, max_row=max_row)
    chart.add_data(data, titles_from_data=False)
    chart.set_categories(cats)
    chart.legend = None
    for s in chart.series:
        s.graphicalProperties.line.solidFill = color
        s.graphicalProperties.line.width = 22000
        s.marker = Marker(symbol="circle", size=5)
        s.marker.graphicalProperties.solidFill = color
    return chart


def _build_piechart(ws_data, data_col, cat_col, max_row, title, width=11, height=8):
    chart = PieChart()
    chart.title = title
    chart.style = 10
    chart.width = width
    chart.height = height
    data = Reference(ws_data, min_col=data_col, min_row=2, max_row=max_row)
    cats = Reference(ws_data, min_col=cat_col, min_row=3, max_row=max_row)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.dataLabels = DataLabelList()
    chart.dataLabels.showPercent = True
    return chart


def export_to_excel(data_file=None, out_path=None):
    """Build the workbook and return the path of the created file."""
    data_file = data_file or DATA_FILE
    data = _read_data(data_file)
    sessions = _completed_sessions(data)

    if not sessions:
        raise ValueError("No completed sessions to export.")

    # ---------- Aggregates ----------
    total_min = sum(s["duracion_minutos"] for s in sessions)
    total_h = total_min / 60

    daily = defaultdict(int)
    monthly = defaultdict(int)
    yearly = defaultdict(int)
    hourly = defaultdict(int)
    for s in sessions:
        daily[s.get("fecha", "")] += s["duracion_minutos"]
        monthly[s.get("fecha", "")[:7]] += s["duracion_minutos"]
        yearly[s.get("fecha", "")[:4]] += s["duracion_minutos"]
        try:
            hour = int(s.get("inicio", "0")[:2])
        except ValueError:
            hour = 0
        hourly[hour] += s["duracion_minutos"]

    daily_items = sorted(daily.items())
    year_items = sorted(yearly.items())
    monthly_items = sorted(monthly.items())
    hour_items = sorted(hourly.items())

    n_days = len(daily)
    n_months = len(monthly)
    n_years = len(yearly)
    avg_day = total_min / n_days
    avg_month = total_min / n_months
    avg_year = total_min / n_years

    top5 = sorted(sessions, key=lambda s: s["duracion_minutos"], reverse=True)[:5]

    # ---------- Workbook ----------
    wb = Workbook()

    # ===== Sheet 1: Sessions (data table) =====
    ws_s = wb.active
    ws_s.title = "Sessions"
    ws_s.sheet_properties.tabColor = "2F5496"
    headers = ["#", "Date", "Start", "End", "Duration (min)", "Duration (h)"]
    for ci, h in enumerate(headers, 1):
        c = ws_s.cell(row=1, column=ci, value=h)
        c.fill = FILL_HEADER
        c.font = FONT_HEADER
        c.alignment = CENTER
        c.border = BORDER
    for i, s in enumerate(sessions, start=2):
        dur = s["duracion_minutos"]
        vals = [i - 1, s.get("fecha", ""), s.get("inicio", ""),
                s.get("fin", ""), dur, round(dur / 60, 2)]
        for ci, v in enumerate(vals, 1):
            c = ws_s.cell(row=i, column=ci, value=v)
            c.border = BORDER
            c.alignment = LEFT if ci == 2 else CENTER
    last = len(sessions) + 1
    ws_s.freeze_panes = "A2"
    ws_s.auto_filter.ref = f"A1:F{last}"
    for col, w in zip("ABCDEF", (5, 12, 10, 10, 15, 12)):
        ws_s.column_dimensions[col].width = w

    # ===== Sheet 2: Calculations =====
    ws_c = wb.create_sheet("Calculations")
    ws_c.sheet_properties.tabColor = "70AD47"
    ws_c.merge_cells("A1:B1")
    c = ws_c["A1"]
    c.value = "METRICS"
    c.fill = FILL_HEADER
    c.font = FONT_SECTION
    c.alignment = CENTER
    ws_c["B1"].fill = FILL_HEADER

    metrics = [
        ("Total sessions", len(sessions)),
        ("Total minutes", total_min),
        ("Total hours", round(total_h, 2)),
        ("Average per session (min)", round(total_min / len(sessions), 2)),
        ("Average per session (h)", round(total_h / len(sessions), 2)),
        ("Active days", n_days),
        ("Average hours per day", round(avg_day / 60, 2)),
        ("Active months", n_months),
        ("Average hours per month", round(avg_month / 60, 2)),
        ("Active years", n_years),
        ("Average hours per year", round(avg_year / 60, 2)),
        ("Longest session (min)", max(sessions, key=lambda x: x["duracion_minutos"])["duracion_minutos"]),
        ("Shortest session (min)", min(sessions, key=lambda x: x["duracion_minutos"])["duracion_minutos"]),
    ]
    ws_c["A2"] = "Metric"
    ws_c["B2"] = "Value"
    for h in (ws_c["A2"], ws_c["B2"]):
        h.fill = FILL_HEADER
        h.font = FONT_HEADER
        h.alignment = CENTER
        h.border = BORDER
    for i, (k, v) in enumerate(metrics, start=3):
        ca = ws_c.cell(row=i, column=1, value=k)
        cb = ws_c.cell(row=i, column=2, value=v)
        ca.border = BORDER
        cb.border = BORDER
        ca.alignment = LEFT
        cb.alignment = CENTER
        cb.font = FONT_BOLD
    ws_c.column_dimensions["A"].width = 26
    ws_c.column_dimensions["B"].width = 14

    # Block 1: sessions per date -> bar chart
    cd1, cv1, max_daily = _write_chart_block(
        ws_c, 4, "Sessions per Date", "Date", "Minutes", daily_items)
    # Block 2: top 5 sessions -> bar chart
    cd2, cv2, max_top = _write_chart_block(
        ws_c, 7, "Top 5 Sessions", "Date", "Minutes",
        [(s.get("fecha", ""), s["duracion_minutos"]) for s in top5])
    # Block 3: minutes per year -> pie chart
    cd3, cv3, max_year = _write_chart_block(
        ws_c, 10, "Minutes per Year", "Year", "Minutes", year_items)
    # Block 4: minutes per hour of day -> line chart
    cd4, cv4, max_hour = _write_chart_block(
        ws_c, 13, "Minutes per Hour of Day", "Hour", "Minutes",
        [(h, m) for h, m in hour_items])

    for col_idx in range(4, 15):
        ws_c.column_dimensions[get_column_letter(col_idx)].width = 11

    # ===== Sheet 3: Dashboard (charts) =====
    ws_d = wb.create_sheet("Dashboard")
    ws_d.sheet_properties.tabColor = "ED7D31"

    # Main text box
    _text_box(ws_d, "A1", "SESSIONS DASHBOARD", ncols=18, fill=FILL_TITLE,
              font=FONT_TITLE, height=32)

    # Average text boxes
    row = 2
    _text_box(ws_d, f"A{row}", f"Average hours per day\n{avg_day / 60:.2f} h",
              ncols=3, fill=FILL_STAT, font=FONT_VALUE, height=36)
    _text_box(ws_d, f"D{row}", f"Average hours per month\n{avg_month / 60:.2f} h",
              ncols=3, fill=FILL_STAT, font=FONT_VALUE, height=36)
    _text_box(ws_d, f"G{row}", f"Average hours per year\n{avg_year / 60:.2f} h",
              ncols=3, fill=FILL_STAT, font=FONT_VALUE, height=36)

    # Bar chart: date x duration
    bar_date = _build_barchart(
        ws_c, cv1, cd1, max_daily, "Duration by Date", "Date",
        "4472C4", show_values=False)
    ws_d.add_chart(bar_date, "A4")

    # Bar chart: top 5 sessions
    bar_top = _build_barchart(
        ws_c, cv2, cd2, max_top, "Top 5 Sessions by Duration", "Date",
        "ED7D31", show_values=True)
    ws_d.add_chart(bar_top, "A20")

    # Pie chart: duration x year
    pie_year = _build_piechart(ws_c, cv3, cd3, max_year, "Duration by Year")
    ws_d.add_chart(pie_year, "L4")

    # Line chart: duration x hour of day
    line_hour = _build_linechart(
        ws_c, cv4, cd4, max_hour, "Duration by Hour of Day",
        "Hour of day", "70AD47")
    ws_d.add_chart(line_hour, "L20")

    for i in range(1, 19):
        ws_d.column_dimensions[get_column_letter(i)].width = 9.5

    # Move Dashboard to the front (first sheet)
    wb.move_sheet("Dashboard", offset=-2)

    # ---------- Save ----------
    if out_path is None:
        stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        out_path = os.path.join(os.path.dirname(data_file),
                                f"McTracker_Report_{stamp}.xlsx")
    wb.save(out_path)
    return out_path


if __name__ == "__main__":
    print(export_to_excel())