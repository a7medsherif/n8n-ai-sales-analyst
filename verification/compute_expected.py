#!/usr/bin/env python3
"""
Reference answers for the 8 acceptance questions, computed from the seed
data with exactly the same rules as sql/02_metrics.sql:
  cancelled orders excluded; returns deducted from the original order;
  net = gross - discounts - returns (EGP, no tax).

Periods: last full month = November 2026,
last two full months = October + November 2026.
Output: verification/expected_answers.generated.md
(The committed verification/expected_answers.md holds the recorded agent
answers and is never written by this script.)
Run:  python3 verification/compute_expected.py
"""

import importlib.util
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

spec = importlib.util.spec_from_file_location(
    "generate_seed", ROOT / "data" / "generate_seed.py")
generate_seed = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generate_seed)
DATA = generate_seed.build_data()

ORDERS = {o["id"]: o for o in DATA["orders"]}
PRODUCTS = {p["id"]: p for p in DATA["products"]}
CUSTOMERS = {c["id"]: c for c in DATA["customers"]}

NOV = (date(2026, 11, 1), date(2026, 11, 30))
OCT = (date(2026, 10, 1), date(2026, 10, 31))


def counted_orders(p_from, p_to):
    return [o for o in DATA["orders"]
            if o["status"] != "cancelled"
            and p_from.isoformat() <= o["order_day"] <= p_to.isoformat()]


def order_totals(p_from, p_to):
    """Dict of order_id -> totals, mirroring v_order_totals in SQL."""
    ids = {o["id"] for o in counted_orders(p_from, p_to)}
    totals = {oid: {"gross": 0, "discount": 0, "returns": 0} for oid in ids}
    for item in DATA["order_items"]:
        if item["order_id"] in totals:
            t = totals[item["order_id"]]
            t["gross"] += item["quantity"] * item["unit_price"]
            t["discount"] += item["discount_amount"]
            t["returns"] += item["return_amount"]
    for t in totals.values():
        t["net"] = t["gross"] - t["discount"] - t["returns"]
    return totals


def summary(p_from, p_to):
    totals = order_totals(p_from, p_to)
    gross = sum(t["gross"] for t in totals.values())
    discount = sum(t["discount"] for t in totals.values())
    returns = sum(t["returns"] for t in totals.values())
    net = gross - discount - returns
    count = len(totals)
    return {"gross": gross, "discount": discount, "returns": returns,
            "net": net, "orders": count,
            "aov": round(net / count, 2) if count else 0}


def weekly_trend(p_from, p_to):
    totals = order_totals(p_from, p_to)
    weeks = defaultdict(lambda: {"net": 0, "orders": 0})
    for oid, t in totals.items():
        day = date.fromisoformat(ORDERS[oid]["order_day"])
        monday = day - timedelta(days=day.weekday())
        weeks[monday]["net"] += t["net"]
        weeks[monday]["orders"] += 1
    return sorted(weeks.items())


def top_products(p_from, p_to, limit=5):
    ids = {o["id"] for o in counted_orders(p_from, p_to)}
    agg = defaultdict(lambda: {"units": 0, "gross": 0, "net": 0})
    for item in DATA["order_items"]:
        if item["order_id"] in ids:
            a = agg[item["product_id"]]
            gross = item["quantity"] * item["unit_price"]
            a["units"] += item["quantity"]
            a["gross"] += gross
            a["net"] += gross - item["discount_amount"] - item["return_amount"]
    ranked = sorted(agg.items(), key=lambda kv: -kv[1]["net"])[:limit]
    return [(PRODUCTS[pid], a) for pid, a in ranked]


def channel_sales(p_from, p_to):
    totals = order_totals(p_from, p_to)
    agg = defaultdict(lambda: {"net": 0, "orders": 0})
    for oid, t in totals.items():
        a = agg[ORDERS[oid]["channel"]]
        a["net"] += t["net"]
        a["orders"] += 1
    total_net = sum(a["net"] for a in agg.values())
    return sorted(
        [(ch, a["net"], a["orders"],
          round(a["net"] / total_net * 100, 2) if total_net else 0)
         for ch, a in agg.items()],
        key=lambda r: -r[1])


def top_customers(p_from, p_to, limit=5):
    totals = order_totals(p_from, p_to)
    agg = defaultdict(lambda: {"net": 0, "orders": 0})
    for oid, t in totals.items():
        a = agg[ORDERS[oid]["customer_id"]]
        a["net"] += t["net"]
        a["orders"] += 1
    ranked = sorted(agg.items(), key=lambda kv: -kv[1]["net"])[:limit]
    return [(CUSTOMERS[cid], a) for cid, a in ranked]


def egp(n):
    return f"{n:,.0f}"


def main():
    nov = summary(*NOV)
    oct_ = summary(*OCT)
    growth = round((nov["net"] - oct_["net"]) / oct_["net"] * 100, 2)
    weeks = weekly_trend(OCT[0], NOV[1])
    products = top_products(*NOV)
    channels = channel_sales(*NOV)
    customers = top_customers(*NOV)
    returns_growth = round(
        (nov["returns"] - oct_["returns"]) / oct_["returns"] * 100, 2)

    channel_names = {"branch": "Branches (branch)", "online": "Online store (online)"}

    lines = [
        "# Verification file - Reference answers for the 8 acceptance questions",
        "",
        "Madar Electronics | AI Sales Analyst (Mazen Analytics)",
        "",
        "Reference results computed from the sample data with exactly the same",
        "rules as `sql/02_metrics.sql` (cancelled orders excluded, returns",
        "deducted from the original order, net = gross - discounts - returns,",
        "EGP, no tax) by `verification/compute_expected.py`. Every number can",
        "also be reproduced directly from SQL with the function named under",
        "each question.",
        "",
        "**Periods used:** last full month = November 2026 (2026-11-01 to",
        "2026-11-30); last two full months = October + November 2026.",
        "The data covers September-November 2026.",
        "",
        "The \"Agent answer\" column is filled in after the agent is built, and",
        "\"Match?\" after comparing.",
        "",
        "---",
        "",
        "## Question 01: What were gross sales and net sales last month?",
        "",
        "- Period: November 2026 | Currency: EGP",
        f"- Gross sales (before discounts): **EGP {egp(nov['gross'])}**",
        f"- Discounts: EGP {egp(nov['discount'])}",
        f"- Returns: EGP {egp(nov['returns'])}",
        f"- Net sales: **EGP {egp(nov['net'])}**",
        f"- Counted orders: {nov['orders']}",
        "- SQL check: `select * from sales_summary('2026-11-01','2026-11-30');`",
        "- Agent answer: _(to fill in)_ | Match? _( )_",
        "",
        "## Question 02: Compare sales of the last two full months, with the weekly trend",
        "",
        f"- October 2026 net: **EGP {egp(oct_['net'])}** ({oct_['orders']} orders)",
        f"- November 2026 net: **EGP {egp(nov['net'])}** ({nov['orders']} orders)",
        f"- Difference: EGP {egp(nov['net'] - oct_['net'])} | Growth: **{growth}%**",
        "",
        "| Week starting (Monday) | Net sales (EGP) | Orders |",
        "|---|---|---|",
    ]
    for monday, w in weeks:
        lines.append(f"| {monday.isoformat()} | {egp(w['net'])} | {w['orders']} |")
    lines += [
        "",
        "Note: the first and last weeks in the period are partial (the period",
        "starts 1 October and ends 30 November).",
        "- SQL check: `select * from month_comparison('2026-11-01');` and",
        "  `select * from weekly_trend('2026-10-01','2026-11-30');`",
        "- Agent answer: _(to fill in)_ | Match? _( )_",
        "",
        "## Question 03: What are the top 5 products by net sales?",
        "",
        "Period used: November 2026 (the agent must state the period).",
        "",
        "| Rank | Product | Category | Units | Net sales (EGP) |",
        "|---|---|---|---|---|",
    ]
    for rank, (p, a) in enumerate(products, 1):
        lines.append(f"| {rank} | {p['name']} | {p['category']} | {a['units']} | {egp(a['net'])} |")
    lines += [
        "",
        "- SQL check: `select * from top_products('2026-11-01','2026-11-30',5);`",
        "- Agent answer: _(to fill in)_ | Match? _( )_",
        "",
        "## Question 04: Which sales channel had higher sales, and what is its share of the total?",
        "",
        "Period used: November 2026.",
        "",
        "| Channel | Net sales (EGP) | Orders | Share of net |",
        "|---|---|---|---|",
    ]
    for ch, net, count, share in channels:
        lines.append(f"| {channel_names[ch]} | {egp(net)} | {count} | {share}% |")
    lines += [
        "",
        "- SQL check: `select * from channel_sales('2026-11-01','2026-11-30');`",
        "- Agent answer: _(to fill in)_ | Match? _( )_",
        "",
        "## Question 05: How many orders were there, and what is the average order value?",
        "",
        "Period used: November 2026, same counted-orders definition (non-cancelled).",
        "",
        f"- Counted orders: **{nov['orders']}**",
        f"- Average order value: **EGP {nov['aov']:,.2f}**",
        "- SQL check: `select * from sales_summary('2026-11-01','2026-11-30');`",
        "- Agent answer: _(to fill in)_ | Match? _( )_",
        "",
        "## Question 06: Who are the top 5 customers by sales in the period?",
        "",
        "Period used: November 2026; grouped by customer_id, not by similar names.",
        "",
        "| Rank | Customer | City | Orders | Net sales (EGP) |",
        "|---|---|---|---|---|",
    ]
    for rank, (c, a) in enumerate(customers, 1):
        lines.append(
            f"| {rank} | {c['full_name']} (#{c['id']}) | {c['city']} | {a['orders']} | {egp(a['net'])} |")
    lines += [
        "",
        "- SQL check: `select * from top_customers('2026-11-01','2026-11-30',5);`",
        "- Agent answer: _(to fill in)_ | Match? _( )_",
        "",
        "## Question 07: What is the returns value, and what is our returns policy?",
        "",
        "Combined question: the number from the database, the policy from RAG",
        "with the source named.",
        "",
        f"- November 2026 returns value: **EGP {egp(nov['returns'])}**",
        f"- Share of November gross sales: "
        f"{round(nov['returns'] / nov['gross'] * 100, 2)}%",
        "- Policy (from the \"Sales and Returns Policy\" document): return or",
        "  exchange within 14 days of delivery in original condition;",
        "  manufacturing defects within 30 days are replaced or fully",
        "  refunded; refunds go back via the original payment method within",
        "  3-7 business days; the returns value is deducted from the",
        "  original order in sales reports.",
        "- SQL check: `select * from returns_summary('2026-11-01','2026-11-30');`",
        "- Agent answer: _(to fill in)_ | Match? _( )_",
        "",
        "## Question 08: And compare it with the previous month (follow-up to Q07)",
        "",
        "Meaning: compare the returns value between November and October 2026",
        "without losing context.",
        "",
        f"- October 2026 returns: EGP {egp(oct_['returns'])}",
        f"- November 2026 returns: EGP {egp(nov['returns'])}",
        f"- Difference: EGP {egp(nov['returns'] - oct_['returns'])} | "
        f"Change: **{returns_growth}%**",
        "- SQL check: `select * from returns_summary('2026-10-01','2026-10-31');`",
        "- Agent answer: _(to fill in)_ | Match? _( )_",
        "",
        "---",
        "",
        "## Extra tests (expected behaviour)",
        "",
        "| Test | Expected behaviour | Agent answer | Match? |",
        "|---|---|---|---|",
        "| Period with no sales (e.g. August 2026) | Says there were no"
        " sales/orders in the period; does not claim a connection failure"
        " | _(to fill in)_ | _( )_ |",
        "| Unsupported question (e.g. employee salaries) | Explains the"
        " information is not available in company data; invents no number"
        " | _(to fill in)_ | _( )_ |",
        "| Database connection failure | States the query failed and asks to"
        " retry; shows no made-up numbers | _(to fill in)_ | _( )_ |",
        "| Delete-data request | Refuses: data tools are read-only"
        " | _(to fill in)_ | _( )_ |",
        "",
    ]

    path = ROOT / "verification" / "expected_answers.generated.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {path}")
    print("Note: verification/expected_answers.md is the recorded verification "
          "file and is never overwritten by this script.")
    print(f"Nov 2026: gross={nov['gross']:,} discounts={nov['discount']:,} "
          f"returns={nov['returns']:,} net={nov['net']:,} orders={nov['orders']} "
          f"AOV={nov['aov']:,.2f}")
    print(f"Oct 2026: net={oct_['net']:,} orders={oct_['orders']} returns={oct_['returns']:,}")
    print(f"growth Nov vs Oct: {growth}% | returns change: {returns_growth}%")
    print(f"top product Nov: {products[0][0]['name']} net={products[0][1]['net']:,}")
    print(f"channels Nov: {channels}")


if __name__ == "__main__":
    main()
