"""Mission 05: interactive Excel dashboard (dropdown filters drive formulas and charts)."""
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, DoughnutChart, LineChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from config import MODES, PROCESSED, REPORTS, ROOT

NAVY = "1F3A5F"
HEAD = dict(font=Font(bold=True, color="FFFFFF"), fill=PatternFill("solid", fgColor=NAVY))


def header(ws, row, col, values):
    for i, v in enumerate(values):
        c = ws.cell(row, col + i, v)
        c.font, c.fill = HEAD["font"], HEAD["fill"]


def main():
    tx = pd.read_csv(PROCESSED / "transactions_clean.csv", keep_default_na=False)
    acc = pd.read_csv(PROCESSED / "accounts_clean.csv", keep_default_na=False)
    br = pd.read_csv(PROCESSED / "branches_clean.csv")
    flagged = pd.read_csv(REPORTS / "suspicious_transactions.csv")
    branch_of = dict(zip(acc.account_id, acc.branch_id.map(dict(zip(br.branch_id, br.branch_name)))))
    risk_of = dict(zip(flagged.transaction_id, flagged.risk_category))

    wb = Workbook()
    dash, calc, data, alerts = (wb.active, wb.create_sheet("Calc"), wb.create_sheet("Data"),
                                wb.create_sheet("Alerts"))
    dash.title = "Dashboard"
    n = len(tx) + 1

    # ---- Data sheet; column J is 1 when the row passes every filter ----
    header(data, 1, 1, ["Transaction", "Account", "Date", "Branch", "Mode", "Type", "Amount",
                        "Status", "Risk", "Include"])
    for i, r in enumerate(tx.itertuples(), 2):
        data.append([r.transaction_id, r.account_id, pd.Timestamp(r.transaction_date).to_pydatetime(),
                     branch_of.get(r.account_id) or "Unmapped", r.transaction_mode, r.transaction_type,
                     r.transaction_amount, r.transaction_status, risk_of.get(r.transaction_id, "None"),
                     f'=IF(AND(C{i}>=Dashboard!$B$3,C{i}<=Dashboard!$D$3,'
                     f'OR(Dashboard!$F$3="All",D{i}=Dashboard!$F$3),'
                     f'OR(Dashboard!$H$3="All",E{i}=Dashboard!$H$3),'
                     f'OR(Dashboard!$J$3="All",I{i}=Dashboard!$J$3)),1,0)'])
        data.cell(i, 3).number_format = "yyyy-mm-dd"

    def rng(col):
        return f"Data!${col}$2:${col}${n}"

    inc = f"{rng('J')},1"

    # ---- Calc sheet ----
    days = pd.date_range(tx.transaction_date.min(), tx.transaction_date.max())
    header(calc, 1, 1, ["Day", "Transactions"])
    for i, d in enumerate(days, 2):
        calc.cell(i, 1, d.to_pydatetime()).number_format = "dd-mmm"
        calc.cell(i, 2, f"=COUNTIFS({inc},{rng('C')},A{i})")

    months = pd.period_range(days[0], days[-1], freq="M")
    header(calc, 1, 4, ["Month", "Transactions", "Start", "End"])
    for i, m in enumerate(months, 2):
        calc.cell(i, 4, m.strftime("%b %Y"))
        calc.cell(i, 6, m.start_time.to_pydatetime()).number_format = "yyyy-mm-dd"
        calc.cell(i, 7, m.end_time.normalize().to_pydatetime()).number_format = "yyyy-mm-dd"
        calc.cell(i, 5, f'=COUNTIFS({inc},{rng("C")},">="&F{i},{rng("C")},"<="&G{i})')

    def breakdown(col, title, values, data_col):
        header(calc, 1, col, [title, "Transactions"])
        letter = calc.cell(1, col).column_letter
        for i, v in enumerate(values, 2):
            calc.cell(i, col, v)
            calc.cell(i, col + 1, f"=COUNTIFS({inc},{rng(data_col)},{letter}{i})")

    modes, branches, risks = list(MODES.values()), sorted(br.branch_name), ["High", "Medium", "Low"]
    breakdown(9, "Mode", modes, "E")
    breakdown(12, "Branch", branches, "D")
    breakdown(15, "Risk", risks, "I")

    # Accounts: count, then a tie-free score (column T) used to rank the top 10
    accounts = sorted(tx.account_id.unique())
    header(calc, 1, 18, ["Account", "Transactions", "RankScore"])
    for i, a in enumerate(accounts, 2):
        calc.cell(i, 18, a)
        calc.cell(i, 19, f"=COUNTIFS({inc},{rng('B')},R{i})")
        calc.cell(i, 20, f"=S{i}+({len(accounts)}-ROW())/100000")
    last = len(accounts) + 1
    header(calc, 1, 22, ["Top account", "Transactions"])
    for k in range(1, 11):
        calc.cell(k + 1, 22, f"=INDEX($R$2:$R${last},MATCH(LARGE($T$2:$T${last},{k}),$T$2:$T${last},0))")
        calc.cell(k + 1, 23, f"=INT(LARGE($T$2:$T${last},{k})+0.5)")

    header(calc, 1, 25, ["Branch list", "Mode list", "Risk list"])
    for col, values in zip((25, 26, 27), (["All"] + branches, ["All"] + modes, ["All"] + risks + ["None"])):
        for i, v in enumerate(values, 2):
            calc.cell(i, col, v)

    # ---- Dashboard ----
    dash["A1"] = "Banking Transaction Monitoring"
    dash["A1"].font = Font(size=18, bold=True, color=NAVY)
    dash["A2"] = "Change the yellow cells to filter. A flag is an alert to investigate, not proof of fraud."
    for label, cell, value in [("From", "B3", days[0].to_pydatetime()), ("To", "D3", days[-1].to_pydatetime()),
                               ("Branch", "F3", "All"), ("Mode", "H3", "All"), ("Risk", "J3", "All")]:
        c = dash[cell]
        c.value, c.fill = value, PatternFill("solid", fgColor="FFF2B3")
        dash.cell(3, c.column - 1, label).font = Font(bold=True)
    dash["B3"].number_format = dash["D3"].number_format = "yyyy-mm-dd"
    for cell, col, size in [("F3", "Y", len(branches) + 2), ("H3", "Z", len(modes) + 2), ("J3", "AA", 6)]:
        dv = DataValidation(type="list", formula1=f"=Calc!${col}$2:${col}${size - 0}")
        dash.add_data_validation(dv)
        dv.add(cell)
    for cell in ("B3", "D3"):
        dv = DataValidation(type="date", operator="between",
                            formula1="DATE(2020,1,1)", formula2="DATE(2030,12,31)")
        dash.add_data_validation(dv)
        dv.add(cell)

    success = f'{rng("H")},"Success"'
    kpis = [("Transactions", f"=SUM({rng('J')})", "#,##0"),
            ("Debit (success, Rs)", f'=SUMIFS({rng("G")},{inc},{rng("F")},"Debit",{success})', "#,##0"),
            ("Credit (success, Rs)", f'=SUMIFS({rng("G")},{inc},{rng("F")},"Credit",{success})', "#,##0"),
            ("Failed", f'=COUNTIFS({inc},{rng("H")},"Failed")', "#,##0"),
            ("Suspicious", f'=COUNTIFS({inc},{rng("I")},"<>None")', "#,##0")]
    for i, (label, formula, fmt) in enumerate(kpis):
        col = 1 + i * 2
        for row, value in [(5, label), (6, formula)]:
            dash.merge_cells(start_row=row, start_column=col, end_row=row, end_column=col + 1)
            c = dash.cell(row, col, value)
            c.alignment = Alignment(horizontal="center")
            c.fill = PatternFill("solid", fgColor="E8EEF5")
        dash.cell(6, col).number_format = fmt
        dash.cell(6, col).font = Font(size=18, bold=True, color=NAVY)
    for letter in "ABCDEFGHIJ":
        dash.column_dimensions[letter].width = 14

    def chart(kind, title, cat_col, val_col, rows, anchor, width=12.5):
        c = kind()
        c.title, c.width, c.height = title, width, 6.5
        c.add_data(Reference(calc, min_col=val_col, min_row=1, max_row=rows + 1), titles_from_data=True)
        c.set_categories(Reference(calc, min_col=cat_col, min_row=2, max_row=rows + 1))
        if kind is DoughnutChart:
            c.dataLabels = DataLabelList()
            c.dataLabels.showVal = True
            c.dataLabels.showSerName = c.dataLabels.showCatName = False
            c.dataLabels.showPercent = c.dataLabels.showLegendKey = False
        else:
            c.legend = None
            c.x_axis.delete = c.y_axis.delete = False
            c.y_axis.scaling.min = 0
            if kind is LineChart:
                for series in c.series:
                    series.smooth = False
        dash.add_chart(c, anchor)

    chart(LineChart, "Daily transactions", 1, 2, len(days), "A8", 25.5)
    chart(LineChart, "Monthly transactions", 4, 5, len(months), "A22")
    chart(BarChart, "Top 10 active accounts", 22, 23, 10, "F22")
    chart(BarChart, "Transaction mode", 9, 10, len(modes), "A36")
    chart(BarChart, "Branch activity", 12, 13, len(branches), "F36")
    chart(DoughnutChart, "Flagged by risk category", 15, 16, len(risks), "A50")

    header(alerts, 1, 1, list(flagged.columns))
    order = flagged.risk_category.map({"High": 0, "Medium": 1, "Low": 2})
    for row in flagged.loc[order.sort_values(kind="stable").index].itertuples(index=False):
        alerts.append(list(row))
    for ws, widths in [(alerts, [14, 12, 18, 18, 14, 90]), (data, [14, 12, 12, 18, 8, 8, 12, 10, 8, 8])]:
        for i, w in enumerate(widths):
            ws.column_dimensions["ABCDEFGHIJ"[i]].width = w
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions

    dash.page_setup.orientation = "portrait"
    dash.page_setup.fitToWidth, dash.page_setup.fitToHeight = 1, 1
    dash.sheet_properties.pageSetUpPr.fitToPage = True
    out = ROOT / "dashboard" / "banking_dashboard.xlsx"
    wb.save(out)
    print(f"Dashboard saved: {out}")


if __name__ == "__main__":
    main()
