"""Workbooks that fetch Börsdata's history with its Excel plugin or Google Sheets add-on (both are included in Pro, the REST API is not).

python make_workbook.py <börsdata export with ID and name> <output folder> [--test] [--files 4]

One formula per company and report type. The reports are ten years of rolling twelve months and twenty years of annual accounts, with report dates.
The filled workbooks hold licensed data: keep them private, NEVER commit them (this repository is public)."""
import argparse
import sys
from pathlib import Path

import pandas as pd
import xlsxwriter

sys.path.insert(0, str(Path(__file__).parent.parent / "momentum"))
from monthly import read_export  # noqa: E402

STEP = 50  # rows for each company, a report table is about 39


def book(path, d, dates, google):
    w = xlsxwriter.Workbook(path)
    bold = w.add_format({"bold": True})

    def put(s, row, col, f):
        if google:
            s.write_formula(row, col, "=" + f)
        else:
            s.write_dynamic_array_formula(row, col, row, col, "=_xll." + f)

    s = w.add_worksheet("companies")
    s.write(0, 0, "All companies in Börsdata", bold)
    put(s, 1, 0, "BD_INSTRUMENTS()")
    for name, call in (("r12", "BD_REPORT_R12({})"), ("year", "BD_REPORT_YEAR({})")):
        s = w.add_worksheet(name)
        s.freeze_panes(0, 2)
        for i, (_, r) in enumerate(d.iterrows()):
            s.write(i * STEP, 0, int(r["id"]), bold)
            s.write(i * STEP, 1, r["name"], bold)
            put(s, i * STEP, 2, call.format(int(r["id"])))
    s = w.add_worksheet("prices")
    for i, x in enumerate(dates):  # every share on one day, side by side
        s.write(0, i * 10, x, bold)
        put(s, 1, i * 10, f'BD_STOCKPRICE_DATE("{x}")')
    w.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("export")
    ap.add_argument("out", type=Path)
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--files", type=int, default=4)
    a = ap.parse_args()
    d = read_export(a.export).drop_duplicates("id")
    a.out.mkdir(parents=True, exist_ok=True)
    if a.test:
        t = d[d["name"].isin(["AAK", "Bulten", "Clas Ohlson", "Evolution", "Volvo B"])]
        for google in (False, True):
            book(a.out / f"borsdata_test_{'google' if google else 'excel'}.xlsx", t, ["2008-06-30", "2018-01-02"], google)
        print(len(t), "companies", t[["id", "name"]].values.tolist())
    else:
        months = [str(x.date()) for x in pd.bdate_range("2006-12-01", pd.Timestamp.today(), freq="BME")]
        for i in range(a.files):
            for google in (False, True):
                book(a.out / f"borsdata_{i + 1}_{'google' if google else 'excel'}.xlsx", d.iloc[i::a.files], months[i::a.files], google)
        print(len(d), "companies,", len(months), "days")
