import csv
import io
import re
from datetime import date
from decimal import Decimal
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FIELDS = "ORDERDATE PRODUCTLINE SALES STATUS".split()
ACTIONS = ["monthly_trend", "product_line_comparison", "sales_decline_analysis", "missing_data_response"]
RULE = "Sum SALES for Shipped orders only by ORDERDATE month and PRODUCTLINE. Change = latest minus prior. Divide by nonzero prior for percent."


def validate(rows):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 5000:
        raise ValueError("Provide 1–5,000 records.")
    clean = []
    for i, row in enumerate(rows, 2):
        item = {}
        for field in FIELDS:
            val = row.get(field) if isinstance(row, dict) else None
            if not isinstance(val, (str, int, float)) or not 1 <= len(str(val).strip()) <= 100:
                raise ValueError(f"Row {i} needs {field} (1–100 characters).")
            item[field] = str(val).strip()
        try:
            if date.fromisoformat(item["ORDERDATE"]).isoformat() != item["ORDERDATE"]:
                raise ValueError
        except ValueError:
            raise ValueError(f"Invalid ORDERDATE at row {i}. Use YYYY-MM-DD.") from None
        if not re.fullmatch(r"[0-9]{1,9}(\.[0-9]{1,2})?", item["SALES"]):
            raise ValueError(f"Invalid SALES at row {i}. Use nonnegative dollars and cents.")
        clean.append(item)
    return clean


def parse(raw):
    if len(raw)>1_000_000 or b"\0" in raw:
        raise ValueError("Use a UTF-8 CSV up to 1 MB.")
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    headers = [s.strip().upper() for s in next(reader, [])]
    missing = set(FIELDS)-set(headers)
    if missing:
        raise ValueError("Missing columns " + ", ".join(sorted(missing)))
    if len(set(headers)) != len(headers):
        raise ValueError("Duplicate headers.")
    rows = []
    for n, values in enumerate(reader, 2):
        if len(values) != len(headers):
            raise ValueError(f"Blank or malformed record {n}.")
        rows.append(dict(zip(headers, values)))
    return validate(rows)


def retrieve(question):
    def tokens(s):
        return {w.rstrip("s") for w in re.findall("[a-z]+", s.lower()) if len(w)>2}
    query = tokens(question)
    if query & {"lost", "drop", "declined", "decrease"}:
        query.add("decline")
    docs = []
    for path in sorted((ROOT / "knowledge_base").glob("*.md")):
        for section in path.read_text(encoding="utf8").strip().split("\n\n"):
            title, body = section.split("\n", 1)
            score = len(tokens(section)&query) + 2*len(tokens(title)&query)
            docs.append((score, dict(title=title[2:], file=path.name, excerpt=body)))
    docs.sort(key=lambda d: -d[0])
    return [d for _, d in docs[:3]]


def delta(a,b):
    if a is None:
        return dict(change=None, percent=None)
    return dict(change=(b-a)/100, percent=round((b-a)*100/a,2) if a else None)


def calculate(rows, plan):
    action = plan["action"]
    if action not in ACTIONS:
        raise ValueError("Unsupported action.")
    out = dict(success=True, selected_action=action, finding="", summary="", metrics={},
               chart_data=dict(monthly=[], products=[]), table_data=[], calculation_rule=RULE,
               rag_sources=[], market_context=[], warnings=[], api_usage=dict(model=0, search=0))

    def missing(reason):
        out.update(selected_action=ACTIONS[3], finding=reason)
        return out

    if action == ACTIONS[3]:
        return missing("Profit requires cost data. This export supports shipped sales only." if plan.get("profit")
                       else "Provide the required metric data or ask about shipped sales.")
    frame = pd.DataFrame(validate(rows))
    frame["month"] = frame.ORDERDATE.str[:7]
    frame["cents"] = frame.SALES.map(lambda s: int(Decimal(s)*100))
    available = sorted(frame.month.unique())
    months = sorted(set(plan.get("months") or available))
    absent = set(months)-set(available)
    if absent:
        return missing("Upload records for " + ", ".join(sorted(absent)))
    shipped = frame[(frame.STATUS.str.casefold()=="shipped") & frame.month.isin(months)]
    if plan.get("product"):
        shipped = shipped[shipped.PRODUCTLINE.str.casefold()==plan["product"].casefold()]
    if shipped.empty:
        return missing("No matching shipped orders. Check period, product line and STATUS.")
    monthly = []
    totals = shipped.groupby("month").cents.sum().to_dict()
    prev = None
    for month in months:
        current = totals.get(month,0)
        if prev and pd.Period(month,"M")-1 != pd.Period(prev,"M"):
            out["warnings"].append(f"Change from {prev} to {month} spans multiple months.")
        monthly.append(dict(month=month, sales=current/100, **delta(totals.get(prev,0) if prev else None,current)))
        prev = month
    products = []
    for name, group in shipped.groupby("PRODUCTLINE"):
        values = group.groupby("month").cents.sum().to_dict()
        a = values.get(months[-2],0) if len(months)>1 else None
        b = values.get(months[-1],0)
        products.append(dict(product=name, previous=a/100 if a is not None else None,
                             current=b/100, total=int(group.cents.sum())/100, **delta(a,b)))
    products.sort(key=lambda p: -p["total"])
    total = sum(totals.values())/100
    loss = min(products,key=lambda p:p["change"] or 0)
    decline = loss if (loss["change"] or 0)<0 else None
    best, worst = products[0], products[-1]
    out.update(metrics=dict(total=total, orders=len(shipped), best=best["product"], worst=worst["product"],
                            decline=decline, percent=monthly[-1]["percent"]),
               chart_data=dict(monthly=monthly,products=products),
               table_data=monthly if action==ACTIONS[0] else products,
               summary=f"{len(shipped)} shipped orders · ${total:,.2f} across {len(months)} month(s)")
    if action==ACTIONS[0]:
        out["finding"] = f"Total shipped sales were ${total:,.2f}. " + " → ".join(
            f"{r['month']} (${r['sales']:,.2f})" for r in monthly[-2:])
    elif action==ACTIONS[1]:
        out["finding"] = f"{best['product']} led with ${best['total']:,.2f}. Lowest was {worst['product']} at ${worst['total']:,.2f}."
    elif len(months)<2:
        return missing("Select two months to measure a decline.")
    else:
        out["finding"] = (f"{loss['product']} declined by ${-loss['change']:,.2f} from {months[-2]} to {months[-1]} "
                          f"(${loss['previous']:,.2f} to ${loss['current']:,.2f})." if decline else "No product line declined.")
    return out
