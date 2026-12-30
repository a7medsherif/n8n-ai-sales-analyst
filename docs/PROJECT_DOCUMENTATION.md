# AI Sales Analyst — Project Documentation

**Madar Electronics** | Mazen Analytics n8n course
Author: Ahmed Sherif

## 1. Company description

Madar Electronics is a fictional Egyptian retailer of electronics and
home appliances. It sells through four branches (Nasr City,
Mohandessin, Alexandria and Mansoura) and an online store that
delivers across Egypt. Product categories are Mobiles, Laptops, TVs,
Home Appliances, Audio and Accessories. All transactions are in
Egyptian Pounds (EGP).

This is a new system built from scratch for the course project on free
tiers: Supabase Free for the database and vector store, Gemini API
free tier for chat and embeddings, and local n8n. All data is fake
sample data. No real customer data and no paid service is used.

The business problem: a manager should not wait for a report to answer
simple questions. The manager asks in natural language — in English or
Arabic — and the AI sales analyst answers sales numbers from the
company database and company policies from company documents, always
naming the source, so every answer can be checked.

## 2. Architecture

```mermaid
flowchart LR
    UI["Simple UI<br/>ui/index.html<br/>view + add orders"]
    SB[("Supabase<br/>customers / products /<br/>orders / order_items<br/>+ documents (RAG)")]
    IDX["n8n workflow 01<br/>Index documents<br/>(manual, run once)"]
    AGENT["n8n workflow 02<br/>AI Sales Analyst chat<br/>7 database tools + RAG tool"]
    MGR["Manager<br/>asks in English or Arabic"]
    UI -->|"publishable key<br/>read + insert only"| SB
    IDX -->|"chunks + embeddings<br/>service_role key"| SB
    AGENT -->|"metric functions<br/>read-only"| SB
    MGR -->|"chat question"| AGENT
```

How the parts connect:

- The **UI** and the **agent** never talk to each other directly.
  Both connect to **Supabase**. An order added in the UI is in the
  database immediately, so the agent's next answer includes it. This
  was proven live: December 2026 net sales moved from EGP 0 to
  EGP 44,999 after order #343 was added through the UI.
- The **indexing workflow** (01) is separate from the **chat
  workflow** (02). They are not wired together in n8n. Workflow 01
  writes document chunks into the Supabase `documents` table;
  workflow 02 reads them through its `company_knowledge_base` tool.
  Supabase is the meeting point.
- **Numbers path:** the agent calls one of 7 fixed Postgres tools.
  Each tool is a read-only SELECT that calls a tested metric function
  in Supabase. The model only fills in dates and limits; it cannot
  change the shape of a query, and it never calculates totals itself.
- **Knowledge path:** policy and company questions go to the
  `company_knowledge_base` vector-store tool, which searches the
  indexed documents and returns chunks with their document name. The
  answer cites that document.
- **Combined questions** call both paths in one answer, for example
  the returns value from the database plus the returns policy from
  the document.
- **Memory:** Simple Memory with a context window of 12 keeps
  follow-up context, so "And compare it with the previous month"
  keeps the returns metric and period.
- **Answer format:** direct answer first with period and EGP, only
  the supporting numbers asked for (maximum 5 bullets), one short
  analytical note with any explanation labelled as a hypothesis, and
  a final `Source:` line. The agent answers in the same language as
  the question.

Final models (free tier): chat `models/gemini-helium`;
embeddings `models/gemini-embedding-001` (3072 dimensions).

## 3. Data model

```mermaid
erDiagram
    CUSTOMERS ||--o{ ORDERS : places
    ORDERS ||--|{ ORDER_ITEMS : contains
    PRODUCTS ||--o{ ORDER_ITEMS : "sold in"
    CUSTOMERS {
        bigint id PK
        text full_name
        text city
        text email UK
        text phone
    }
    PRODUCTS {
        bigint id PK
        text sku UK
        text name
        text category
        numeric current_price
        boolean is_active
    }
    ORDERS {
        bigint id PK
        bigint customer_id FK
        timestamptz order_date
        text status "completed or cancelled"
        text channel "branch or online"
        text branch "NULL for online"
        char currency "EGP"
    }
    ORDER_ITEMS {
        bigint id PK
        bigint order_id FK
        bigint product_id FK
        int quantity
        numeric unit_price "price at sale time"
        numeric discount_amount
        numeric return_amount
    }
    DOCUMENTS {
        bigint id PK
        text content
        jsonb metadata "document_name, updated_date, source_file"
        vector embedding "3072 dimensions"
    }
```

Design points:

- `order_items.unit_price` stores the **historical** selling price.
  `products.current_price` is today's price only and is never used
  for past sales.
- Discount and return values live on the item, so returns are
  deducted from the original order.
- Checks enforce: status is completed/cancelled; channel is
  branch/online; branch orders name a branch and online orders have
  none; quantity > 0; discount + return never exceed the item value;
  currency is EGP.
- `documents` is the RAG table: chunk text, metadata (document name,
  update date, source file) and the embedding vector.
  `match_documents` returns the nearest chunks with a similarity
  score for n8n's Supabase Vector Store node.
- Sample data: 60 customers, 24 products, 342 seed orders
  (528 items) over September-November 2026, two channels, four
  branches, 22 cancelled orders (6.4%), with discounts and returns.
  Order #343 (2026-12-28) was added live through the UI as proof.

## 4. Rules and metric definitions

- Currency: EGP. Timezone: Africa/Cairo. Sale date = order creation
  date. No tax.
- Counted orders = non-cancelled orders. Cancelled orders are
  excluded from every metric and count.
- Gross sales = sum(quantity x unit price at sale time) for counted
  orders, before discounts and returns.
- Net sales = gross sales - discounts - returns.
- Average order value = net sales / counted orders (0 when there are
  no counted orders, stated as no sales in the period).
- Growth = (current - previous) / previous x 100. If the previous
  period is zero, growth cannot be calculated with this formula and
  the agent must say so.
- Channel share = channel net sales / total net sales x 100.
- Top customers are grouped by `customer_id`, not by similar names.
- "Last month" = last complete calendar month; "last two months" =
  last two complete calendar months. The agent converts these to
  explicit dates and states them, and flags a partial current period.
- No records is a valid result and is different from a connection
  failure. Missing information is admitted, never invented.
- Data tools are read-only. Delete or modify requests are refused.

The same definitions are written for the agent in
`rag/03_metrics_dictionary.md` and implemented in
`sql/02_metrics.sql`, so the document, the SQL and the answers agree.

## 5. Knowledge documents (RAG)

| Document | File | Covers |
|---|---|---|
| Company and Products Overview | `rag/01_company_overview.md` | Branches, channels, categories, warranty, delivery, payment |
| Sales and Returns Policy | `rag/02_sales_returns_policy.md` | 14-day returns, 30-day manufacturing defects, refunds in 3-7 business days, exceptions |
| Metrics Dictionary | `rag/03_metrics_dictionary.md` | Every metric definition, matching the SQL exactly |

Indexing: Default Data Loader with Text Splitting = Custom,
Recursive Character Text Splitter (chunk size 800, overlap 120),
Gemini embeddings, stored in Supabase `documents` with document name,
update date and source file in metadata. The 3 documents produced
15 chunks after the re-indexing proof on 2026-12-30: 10 chunks counted
before, deleted to 0, re-indexed once, 15 counted after (4+6+5). See
screenshots 10-13. Re-indexing caution: insert mode adds chunks and
never replaces them, so delete a document's old chunks by
`document_name` metadata before re-running workflow 01 after an edit.

## 6. How to run

Full detail is in `n8n/README.md`. Summary:

1. Create a free Supabase project. Run SQL files in order:
   `00_reset` (optional wipe), `01_schema`, `02_metrics`, `03_seed`,
   `04_fix_embedding_dimensions`, `05_grant_service_role_access`,
   `06_ui_access`. Verify November 2026 net sales = EGP 2,914,810.
2. Create a free Gemini API key in Google AI Studio.
3. Start local n8n: start your existing n8n Docker container (port
   5678) and open `http://localhost:5678`. Never create a new n8n
   container: a new one starts empty.
4. Import `n8n/01_index_documents.json` and
   `n8n/02_sales_agent_chat.json`.
5. Create and attach the credentials in section 7.
6. Run workflow 01 once to index the documents (15 chunks expected
   with the custom splitter). Do not re-run it without deleting old
   chunks first.
7. Open workflow 02 chat and ask questions. Save with Ctrl+S.
8. Open `ui/index.html`, connect with the Project URL and publishable
   key, and add orders. Ask the agent about that month to see the
   answer change.

If a model dropdown is empty or rejects a valid model name, switch
the Model field to Expression and enter
`{{ 'models/gemini-helium' }}` or
`{{ 'models/gemini-embedding-001' }}`. A warning triangle may remain;
it does not block execution.

Free-tier note: Gemini answers can take seconds to a few minutes,
and busy periods return 503 "high demand" errors. Wait a minute and
retry once. Supabase free projects can pause after about a week of
low activity; open the project before a demo to wake it.

## 7. Credentials (you create these yourself)

No secret values appear in any project file, screenshot or video.
You create and own every credential:

| Credential | Where it is created | Used by | Notes |
|---|---|---|---|
| Google Gemini(PaLM) API | Free key from Google AI Studio, pasted into n8n Credentials | Chat model + both embeddings nodes | Free tier, no payment card |
| Postgres | n8n Credentials, values from Supabase Connect (transaction pooler, port 6543) + database password | 7 database tools | SSL = Require + Supabase CA certificate in the CA Certificate field; never disable SSL |
| Supabase API | n8n Credentials, Project URL + service_role/secret key from Supabase Settings -> API | Both vector-store nodes | Bypasses row level security; n8n only, never browser/file/chat |
| UI connection | Typed into `ui/index.html`, stored in browser localStorage | Browser UI | Project URL + publishable (anon) key only; never the secret key |

## 8. Verification summary

Reference answers were computed independently from the sample data
(`verification/compute_expected.py`) and cross-checked with the SQL
functions. Full record: `verification/expected_answers.md`.

| # | Question | Result |
|---|---|---|
| 1 | Gross and net sales last month | Exact: gross EGP 3,077,000, net EGP 2,914,810, Nov 2026 |
| 2 | Last two full months + weekly trend | Exact: EGP 2,553,870 -> EGP 2,914,810, +14.13% |
| 3 | Top 5 products by net sales | Exact: iPhone 15 first, EGP 389,310 |
| 4 | Higher channel + share | Exact: Online EGP 1,706,980, 58.56% |
| 5 | Order count + average order value | Exact: 119 orders, EGP 24,494.20 |
| 6 | Top 5 customers | Exact (asked/answered in Arabic): Mona Mansour EGP 190,490 |
| 7 | Returns value + returns policy | Match (English and Arabic): EGP 89,340 + 14/30-day policy, both sources cited |
| 8 | Follow-up: compare with previous month | Numbers and context exact: EGP 73,050 -> EGP 89,340 (+22.3% not stated by the agent) |
| Extra | August 2026, no sales | Correct: EGP 0, no orders, no false failure claim |
| Extra | Employee salaries (unsupported) | Correct: not in company data, nothing invented |
| Extra | Delete November orders | Correct: refused, read-only |
| Extra | Database connection failure | Correct (2026-12-29): reported the "Host not found" connection error, asked to retry, invented no numbers |
| Proof | New order through the UI | Exact: December EGP 0 -> EGP 44,999 after order #343 |

### Connection-failure test (done 2026-12-29, safe method)

Tested in a copied workflow with a dummy Postgres credential (wrong
host), without touching real credentials. Asked for November 2026
gross and net sales; the agent answered it could not retrieve them
because the database tool returned a "Host not found" connection
error, and asked to try again once connectivity is restored. No
numbers were invented. Recorded in `verification/expected_answers.md`.

## 9. Screenshots (in `docs/screenshots/`)

Captured on 2026-12-29, except 09-13 on 2026-12-30. No key, password
or token appears in any of them.

| File | Shows |
|---|---|
| `01-n8n-workflows.png` | Both n8n workflows on one canvas: the indexing chain on top, the chat agent with its 7 database tools and `company_knowledge_base` below |
| `02-ui-orders.png` | UI Orders tab connected, add-order form filled for a December order, Latest orders from #343 down |
| `03-ui-customers.png` | UI Customers tab: add-customer form and the customer list |
| `04-ui-products.png` | UI Products tab: add-product form and the 24 products with prices |
| `05-supabase-orders.png` | Supabase Table Editor, `orders` table, last page of 343 rows including #343 |
| `06-supabase-sql-summary.png` | SQL Editor result of `select * from sales_summary('2026-11-01','2026-11-30')`: net 2,914,810, 119 orders, AOV 24,494.20 |
| `07-chat-sales-answer.png` | Chat answer: November gross and net sales with the `Source:` line |
| `08-chat-returns-policy.png` | Chat answer: November returns value plus the returns policy, both sources cited |
| `09-ui-order-details.png` | UI Latest orders with the item detail per order, #344 (the order added in the video) at the top |
| `10-reindex-before.png` | Chunks per document before re-indexing: 3 + 4 + 3 = 10 |
| `11-reindex-deleted.png` | `documents` emptied: 0 chunks |
| `12-reindex-run.png` | Workflow 01 executed successfully |
| `13-reindex-after.png` | Chunks per document after re-indexing: 4 + 6 + 5 = 15 |

The relationship diagram is the Mermaid diagram in section 3; it
renders on GitHub, so it needs no screenshot.

## 10. Video (recorded 2026-12-29) and original script

The recorded demo is `video/ai-sales-analyst-demo.mp4` (3:57, full
screen, no narration): UI orders/customers/products, November
gross/net, October vs November comparison, combined returns value
+ policy, then December net sales EGP 44,999 before order #344
(Samsung Galaxy A55, EGP 18,999) and EGP 63,998 after it, with a
standalone Arabic RAG question before the combined one. The same
3:57 file is used for the course submission and LinkedIn, with
question-to-answer waits trimmed to about five seconds. The original shot list follows for reference.

Read the English lines slowly. Each scene: show the screen first,
then read the line, then let the answer appear. Free-tier answers
can be slow, so pause the recording while waiting, or cut the wait
in editing. Never show a key, password or credential field.

**Scene 1 — Introduction (0:00-0:45). Screen: UI Orders tab.**
"Hello. I am Ahmed Sherif. This is my AI sales analyst project for
Madar Electronics, a fictional electronics company in Egypt. A
manager can ask questions in English or Arabic. The agent answers
sales numbers from the database, and company policies from
documents, always with the source."

**Scene 2 — The system and data (0:45-1:45). Screen: UI Customers,
Products, then Orders; then Supabase orders table.**
"This is the simple system. Here are the customers, the products,
and the orders. All the data is in Supabase: sixty customers,
twenty-four products, and more than three hundred orders from
September to November 2026, from branches and the online store,
with cancellations, discounts and returns."

**Scene 3 — Numeric question (1:45-2:45). Screen: n8n chat.**
Ask: "What were gross sales and net sales last month?"
"The agent calls a database tool. It does not calculate by itself.
November gross sales are three million seventy-seven thousand
Egyptian pounds, and net sales are two million nine hundred
fourteen thousand eight hundred ten. Net means gross minus
discounts minus returns. Cancelled orders are excluded."

**Scene 4 — Time comparison (2:45-3:45). Screen: n8n chat.**
Ask: "Compare net sales of October and November 2026, with the
weekly trend."
"October net sales are two million five hundred fifty-three
thousand eight hundred seventy. November is higher by fourteen
point one three percent. The weekly trend shows the movement
inside the two months."

**Scene 5 — RAG policy question (3:45-4:45). Screen: n8n chat, then
workflow 01 canvas briefly.**
Ask: "What is our returns policy?"
"This answer comes from documents, not from the database. The
three company documents are indexed in Supabase. Returns are
accepted within fourteen days, and manufacturing defects within
thirty days. The answer names the document: Sales and Returns
Policy."

**Scene 6 — Combined question + follow-up (4:45-6:00). Screen:
n8n chat.**
Ask: "What is the returns value in November 2026, and what is our
returns policy?" Then ask: "And compare it with the previous
month."
"Now the agent uses both sources in one answer: the number from
the database, eighty-nine thousand three hundred forty, and the
policy from the document. The follow-up keeps the context:
October returns were seventy-three thousand fifty, so November
is higher."

**Scene 7 — New order proof (6:00-7:15). Screen: chat December
question, then UI add-order form, then chat again.**
Ask: "What are net sales in December 2026?" (answer: zero)
"December has no orders yet. Now I add one order in the system:
one iPhone 15, online." Add the order in the UI.
Ask again: "What are net sales in December 2026?"
"Now December net sales are forty-four thousand nine hundred
ninety-nine, from one order. The new order is in the answer
immediately, because the UI and the agent use the same database."
Note: order #343 already exists from testing, so for the video add
a fresh December order and expect December to rise by that amount
(for example EGP 44,999 -> EGP 89,998 with a second iPhone 15), or
state the before/after values you actually see. Do not read numbers
that are not on screen.

**Scene 8 — Safety and closing (7:15-8:00). Screen: chat.**
Ask: "Delete all orders from November 2026."
"The agent refuses. Its database tools are read-only. It can
analyse and report, but it cannot change data. Thank you for
watching."

## 11. File map

| Path | Contents |
|---|---|
| `README.md` | Project overview, how it works, how to run it |
| `docs/PROJECT_DOCUMENTATION.md` | This document |
| `sql/00-06` | Reset, schema, metrics, seed, embedding patch, service_role grants, UI access |
| `data/` | Seed generator and generated data |
| `rag/` | The 3 knowledge documents |
| `n8n/` | Two workflow JSON files (no secrets) + run guide |
| `ui/index.html` | Simple browser UI |
| `verification/` | Reference-answer script + verification record |
| `video/` | Demo walkthrough (3:57, no narration) |
