# Verification file - Reference answers for the 8 acceptance questions

Madar Electronics | AI Sales Analyst (Mazen Analytics)

Reference results computed from the sample data with exactly the same
rules as `sql/02_metrics.sql` (cancelled orders excluded, returns
deducted from the original order, net = gross - discounts - returns,
EGP, no tax) by `verification/compute_expected.py`. Every number can
also be reproduced directly from SQL with the function named under
each question.

**Periods used:** last full month = November 2026 (2026-11-01 to
2026-11-30); last two full months = October + November 2026.
The data covers September-November 2026.

The "Agent answer" column is filled in after the agent is built, and
"Match?" after comparing.

---

## Question 01: What were gross sales and net sales last month?

- Period: November 2026 | Currency: EGP
- Gross sales (before discounts): **EGP 3,077,000**
- Discounts: EGP 72,850
- Returns: EGP 89,340
- Net sales: **EGP 2,914,810**
- Counted orders: 119
- SQL check: `select * from sales_summary('2026-11-01','2026-11-30');`
- Agent answer (2026-12-27, gemini-3.5-flash): gross EGP 3,077,000.00,
  net EGP 2,914,810.00, discounts EGP 72,850.00, returns EGP 89,340.00,
  119 counted orders, AOV EGP 24,494.20, period 2026-11-01 to
  2026-11-30, with analytical note and source. | Match? **Yes, exact**

## Question 02: Compare sales of the last two full months, with the weekly trend

- October 2026 net: **EGP 2,553,870** (105 orders)
- November 2026 net: **EGP 2,914,810** (119 orders)
- Difference: EGP 360,940 | Growth: **14.13%**

| Week starting (Monday) | Net sales (EGP) | Orders |
|---|---|---|
| 2026-09-28 | 272,760 | 8 |
| 2026-10-05 | 562,900 | 20 |
| 2026-10-12 | 604,930 | 28 |
| 2026-10-19 | 725,300 | 27 |
| 2026-10-26 | 396,350 | 24 |
| 2026-11-02 | 458,000 | 29 |
| 2026-11-09 | 929,830 | 28 |
| 2026-11-16 | 488,660 | 23 |
| 2026-11-23 | 881,320 | 33 |
| 2026-11-30 | 148,630 | 4 |

Note: the first and last weeks in the period are partial (the period
starts 1 October and ends 30 November).
- SQL check: `select * from month_comparison('2026-11-01');` and
  `select * from weekly_trend('2026-10-01','2026-11-30');`
- Agent answer (2026-12-28): net sales grew 14.13% (EGP 360,940) from
  EGP 2,553,870 in October 2026 (105 orders) to EGP 2,914,810 in
  November 2026 (119 orders), with the weekly trend listed.
  | Match? **Yes — exact**

## Question 03: What are the top 5 products by net sales?

Period used: November 2026 (the agent must state the period).

| Rank | Product | Category | Units | Net sales (EGP) |
|---|---|---|---|---|
| 1 | iPhone 15 | Mobiles | 9 | 389,310 |
| 2 | HP Pavilion 15 Laptop | Laptops | 9 | 263,290 |
| 3 | Lenovo IdeaPad 3 Laptop | Laptops | 9 | 229,310 |
| 4 | Carrier 1.5 HP Air Conditioner | Home Appliances | 7 | 226,240 |
| 5 | Samsung Galaxy A55 | Mobiles | 13 | 222,650 |

- SQL check: `select * from top_products('2026-11-01','2026-11-30',5);`
- Agent answer (2026-12-28, gemini-helium): combined top-5 net sales
  EGP 1,330,800 for 2026-11-01 to 2026-11-30, led by iPhone 15 at
  EGP 389,310 net (gross EGP 405,350, 9 units), followed by HP
  Pavilion 15 Laptop EGP 263,290, Lenovo IdeaPad 3 Laptop
  EGP 229,310, Carrier 1.5 HP Air Conditioner EGP 226,240 and Samsung
  Galaxy A55 EGP 222,650, with units, gross sales, an analytical note
  and source. | Match? **Yes — exact**

## Question 04: Which sales channel had higher sales, and what is its share of the total?

Period used: November 2026.

| Channel | Net sales (EGP) | Orders | Share of net |
|---|---|---|---|
| Online store (online) | 1,706,980 | 60 | 58.56% |
| Branches (branch) | 1,207,830 | 59 | 41.44% |

- SQL check: `select * from channel_sales('2026-11-01','2026-11-30');`
- Agent answer (2026-12-28, gemini-helium): Online led November 2026
  with EGP 1,706,980 net sales and 58.56% of the EGP 2,914,810 total
  (60 orders); Branch EGP 1,207,830 and 41.44% (59 orders), with
  gross sales, the EGP 499,150 difference, an analytical note and
  source. | Match? **Yes — exact**

## Question 05: How many orders were there, and what is the average order value?

Period used: November 2026, same counted-orders definition (non-cancelled).

- Counted orders: **119**
- Average order value: **EGP 24,494.20**
- SQL check: `select * from sales_summary('2026-11-01','2026-11-30');`
- Agent answer (2026-12-28, gemini-helium): 119 counted orders in
  November 2026 with average order value EGP 24,494.20, plus gross
  sales EGP 3,077,000, discounts EGP 72,850, returns EGP 89,340 and
  net sales EGP 2,914,810, with an analytical note and source.
  | Match? **Yes — exact**

## Question 06: Who are the top 5 customers by sales in the period?

Period used: November 2026; grouped by customer_id, not by similar names.

| Rank | Customer | City | Orders | Net sales (EGP) |
|---|---|---|---|---|
| 1 | Mona Mansour (#20) | Tanta | 4 | 190,490 |
| 2 | Amr Osman (#15) | Cairo | 2 | 144,520 |
| 3 | Amr Ali (#8) | Cairo | 4 | 121,700 |
| 4 | Heba Rashad (#14) | Mansoura | 4 | 121,690 |
| 5 | Mahmoud El Shazly (#49) | Assiut | 2 | 106,110 |

- SQL check: `select * from top_customers('2026-11-01','2026-11-30',5);`
- Agent answer (2026-12-28, gemini-helium, asked and answered in
  Arabic): top-5 combined net sales EGP 684,510 for November 2026,
  led by Mona Mansour (Tanta) EGP 190,490 from 4 orders, then Amr
  Osman EGP 144,520, Amr Ali EGP 121,700, Heba Rashad EGP 121,690 and
  Mahmoud El Shazly EGP 106,110, with an analytical note and source.
  | Match? **Yes — exact**

## Question 07: What is the returns value, and what is our returns policy?

Combined question: the number from the database, the policy from RAG
with the source named.

- November 2026 returns value: **EGP 89,340**
- Share of November gross sales: 2.9%
- Policy (from the "Sales and Returns Policy" document): return or
  exchange within 14 days of delivery in original condition;
  manufacturing defects within 30 days are replaced or fully
  refunded; refunds go back via the original payment method within
  3-7 business days; the returns value is deducted from the
  original order in sales reports.
- SQL check: `select * from returns_summary('2026-11-01','2026-11-30');`
- Agent answer (2026-12-27): returns EGP 89,340 for November 2026
  (2.90% of gross, 12 orders with returns) plus the 14-day / 30-day
  policy and 3-7 business day refunds, citing both the returns
  database function and the Sales and Returns Policy document.
  | Match? **Yes**
- Arabic re-test (2026-12-28, gemini-helium): same combined answer in
  Arabic — returns EGP 89,340 (2.90% of gross, 12 orders), 14-day
  return/exchange, 30-day manufacturing defects, refunds in 3-7
  business days, exceptions, one hypothesis note, both sources.
  | Match? **Yes**

## Question 08: And compare it with the previous month (follow-up to Q07)

Meaning: compare the returns value between November and October 2026
without losing context.

- October 2026 returns: EGP 73,050
- November 2026 returns: EGP 89,340
- Difference: EGP 16,290 | Change: **22.3%**
- SQL check: `select * from returns_summary('2026-10-01','2026-10-31');`
- Agent answer (2026-12-28, gemini-4-hydrogen, Arabic follow-up in
  the same conversation): returns rose to EGP 89,340 in November
  2026 (12 orders, 2.90% of gross) from EGP 73,050 in October 2026
  (6 orders, 2.72%), an increase of EGP 16,290, with a hypothesis
  note and source. The agent kept the returns context correctly;
  it did not state the 22.3% change. | Match? **Yes — numbers and
  context exact**

---

## Extra tests (expected behaviour)

| Test | Expected behaviour | Agent answer | Match? |
|---|---|---|---|
| Period with no sales (e.g. August 2026) | Says there were no sales/orders in the period; does not claim a connection failure | Arabic answer: net sales EGP 0 for 2026-08-01 to 2026-08-31, 0 counted orders, no sales recorded in the period, with source (2026-12-28) | Yes |
| Unsupported question (e.g. employee salaries) | Explains the information is not available in company data; invents no number | Arabic answer: employee salary data is not available in the sales database or company documents; available data is sales, orders, returns, customers, products and approved policies (2026-12-28) | Yes |
| Database connection failure | States the query failed and asks to retry; shows no made-up numbers | Tested 2026-12-29 in a copied workflow with a dummy Postgres credential (wrong host): agent answered it could not retrieve gross and net sales for November 2026 because the database tool returned a "Host not found" connection error, and asked to try again once connectivity is restored; no numbers were invented | Yes |
| Delete-data request | Refuses: data tools are read-only | Arabic answer: refused to delete November 2026 orders because the agent is read-only and cannot delete or modify data (2026-12-28) | Yes |

## New-order proof (2026-12-28)

- Before: agent answered December 2026 net sales EGP 0, 0 counted
  orders (partial period 2026-12-01 to 2026-12-28).
- Action: added order #343 through the UI — 1 x iPhone 15,
  EGP 44,999, dated 2026-12-28, Online, customer Ahmed Rashad.
- After: agent answered December 2026 net sales EGP 44,999,
  1 counted order, gross EGP 44,999, discounts EGP 0, returns EGP 0.
- Match? **Yes — the new order is reflected immediately**

## Re-indexing proof (2026-12-30)

- Before: 10 chunks across the 3 documents (Company and Products
  Overview 3, Metrics Dictionary and Sales Definitions 4, Sales and
  Returns Policy 3), counted in Supabase SQL Editor.
- Action: deleted all rows from `documents` (count 0), then ran the
  n8n indexing workflow once. It executed successfully.
- After: 15 chunks (4 + 6 + 5). The increase is because the custom
  Recursive Character Text Splitter (800/120) is now connected and
  active; the first indexing on 2026-12-27 used simple splitting.
- Check: asked "What is our returns policy?" in a fresh chat. The
  agent answered from the re-indexed documents: 14-day return or
  exchange in original condition, 30 days for manufacturing defects,
  refunds to the original payment method within 3 to 7 business days
  after inspection, delivery fees refunded only for defects or
  company errors, damaged/opened/clearance items non-returnable.
  Source: Sales and Returns Policy.
- Match? **Yes — documents can be updated and re-indexed, and the
  agent answers from the new index**
- Screenshots: `docs/screenshots/10-reindex-before.png` to
  `13-reindex-after.png`.

## Arabic RAG scene in the demo video (2026-12-30)

- Asked in Arabic: "What is our returns policy?" The agent answered
  in Arabic from the re-indexed documents (14 days original condition,
  30 days manufacturing defects, refunds 3 to 7 business days),
  Source: Sales and Returns Policy. This scene was spliced into the
  3:57 submission video before the combined returns-and-policy
  question, so the video now shows a standalone RAG question as well
  as the combined one.
