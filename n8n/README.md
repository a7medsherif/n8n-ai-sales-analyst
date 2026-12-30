# n8n Workflows — AI Sales Analyst (Madar Electronics)

Two importable workflows. Neither file contains secrets; credential
fields hold placeholder names only, and you create the real
credentials yourself in n8n.

| File | What it does |
|---|---|
| `01_index_documents.json` | Manual run. Loads the 3 company documents, splits them (Recursive Character Text Splitter, chunk 800 / overlap 120), embeds them with Gemini, and inserts them into the Supabase `documents` table. This is the RAG knowledge base. |
| `02_sales_agent_chat.json` | Chat Trigger -> AI Agent with Simple Memory (window 12), 7 read-only Postgres database tools, and the `company_knowledge_base` RAG tool. Answers in the same language as the question, in a concise format ending with a `Source:` line. |

The two workflows are **not wired to each other**. Workflow 01 runs
once (and again only after a document edit) and writes chunks into
Supabase. Workflow 02 reads sales numbers from Supabase metric
functions and policy answers from the same `documents` table through
its RAG tool. Supabase is the connection point.

Final verified state (2026-12-30): indexing stored 15 chunks after the
2026-12-30 re-indexing proof (10 before); all 8 acceptance questions
passed; UI proof order #343 (1 x iPhone 15, EGP 44,999, 2026-12-28,
Online) moved December 2026 net sales in the agent's answer from EGP 0
to EGP 44,999.

## 0. Local n8n rule (important)

Always start your existing n8n Docker container (port 5678), then
open `http://localhost:5678`. Never create a new n8n container: a new container is an empty instance with no workflows
or credentials, which looks like everything was deleted. Closing the
browser tab deletes nothing; workflows and credentials persist in the
container, and data persists in Supabase.

## 1. Database first (SQL files 00-06, in order)

Run in the Supabase SQL Editor, in order, on a fresh project:

1. `sql/00_reset.sql` — optional, destructive wipe before a clean
   rebuild only.
2. `sql/01_schema.sql` — tables, keys, checks, pgvector `documents`
   with `embedding vector(3072)`, `match_documents`.
3. `sql/02_metrics.sql` — `v_order_totals` + 7 read-only metric
   functions (`sales_summary`, `month_comparison`, `weekly_trend`,
   `top_products`, `channel_sales`, `top_customers`,
   `returns_summary`).
4. `sql/03_seed.sql` — 60 customers, 24 products, 342 orders /
   528 items, September-November 2026.
5. `sql/04_fix_embedding_dimensions.sql` — one-time patch to
   `vector(3072)`; idempotent, refuses if old-dimension embeddings
   exist.
6. `sql/05_grant_service_role_access.sql` — service_role privileges
   for the vector store (fixes "permission denied for table
   documents 403").
7. `sql/06_ui_access.sql` — row level security + anon read/insert-only
   policies for the browser UI (8 policies).

Verify: `select * from sales_summary('2026-11-01','2026-11-30');`
must return gross 3,077,000, discounts 72,850, returns 89,340,
net 2,914,810, 119 orders, AOV 24,494.20 (all EGP).

## 2. Create the three n8n credentials (you do this yourself)

Secrets never go in files or chat. In n8n: **Credentials -> Add
credential**, then open each node below and select the credential.
Nodes with a red warning triangle are missing one.

### A. Google Gemini(PaLM) API
- Free key from Google AI Studio (aistudio.google.com -> Get API key).
- Credential type **Google Gemini(PaLM) API**; paste the key; Host
  stays `https://generativelanguage.googleapis.com`.
- Attach to: **Google Gemini Chat Model** (workflow 02) and
  **Embeddings Google Gemini** (both workflows).

### B. Postgres (the 7 database tools)
- In Supabase click **Connect** and use the **Transaction pooler**
  values: host like `aws-0-eu-west-1.pooler.supabase.com`, port
  **6543**, database `postgres`, user `postgres.<project-ref>`, and
  the database password set at project creation.
- Credential type **Postgres**. Set **SSL = Require**.
- If the connection test fails with "The SSL certificate is not
  trusted", download the CA certificate from Supabase
  (**Database -> Settings -> SSL Configuration -> Download
  certificate**), open it in a text editor, and paste the full PEM
  text into the credential's **CA Certificate** field. Do not disable
  SSL: the database password would travel unencrypted.
- Attach the same credential to all seven **(database)** tool nodes.
- The direct connection (port 5432) is IPv6-only on the free tier and
  often fails from home networks; the pooler on 6543 is the reliable
  choice.

### C. Supabase API (vector store)
- Supabase **Settings -> API**: Project URL + **service_role** key
  (newer projects: **secret** key). The anon/publishable key cannot
  insert into `documents`.
- Credential type **Supabase API**.
- Attach to: **Supabase Vector Store** (workflow 01) and
  **company_knowledge_base** (workflow 02).
- The service_role key bypasses row level security: n8n Credentials
  only, never a file, chat, screenshot or browser page.

### D. UI connection (not an n8n credential)
- Open `ui/index.html`, enter the Project URL and the **publishable
  (anon) key** — the opposite key from n8n, because the UI runs in
  the browser. Values are stored only in the browser's localStorage.
- Never paste the secret/service_role key into the UI.

## 3. Models (final, free tier)

- Chat: `models/gemini-helium`.
- Embeddings: `models/gemini-embedding-001` — 3072 dimensions,
  matching `embedding vector(3072)`. Google shut down the previous
  embedding model on 2026-01-14, and n8n's embeddings node has no
  output-dimension setting, so the column uses the model's native
  size. Indexing and querying must use the same model; changing it
  means deleting all chunks and re-indexing.
- **Expression workaround:** if a Model dropdown is empty or says a
  valid model is "not supported", switch the field from Fixed to
  **Expression** and enter `{{ 'models/gemini-helium' }}` (chat)
  or `{{ 'models/gemini-embedding-001' }}` (embeddings). A warning
  triangle may remain; it does not block execution. This was needed
  live.
- Simple Memory context window: **12**. A window of 6 cut tool-call
  history mid-conversation and caused Gemini 400 errors on follow-up
  questions.
- Free-tier behaviour to expect: answers can take from a few seconds
  to a few minutes, and busy periods return 503 "high demand"
  errors. Wait a minute and retry the same question once; do not
  redesign around it.

## 4. Import and run

1. Start your n8n Docker container; open `http://localhost:5678`.
2. **Workflows -> ... -> Import from File**: import
   `01_index_documents.json`, then `02_sales_agent_chat.json`.
3. Attach credentials A-C as above. In workflow 01, confirm the
   **Default Data Loader** has **Text Splitting = Custom** so the
   Recursive Character Text Splitter is connected (in Simple mode
   there is no splitter port).
4. Run workflow 01 **once** with Execute Workflow. Expected: 3
   documents become 15 chunks with the custom text splitter (800/120)
   in Supabase `documents`, with metadata `document_name`,
   `updated_date`, `source_file`.
5. Open workflow 02 chat and ask the test questions below.
6. Save with Ctrl+S.

### Re-indexing caution
Insert mode always adds chunks; it never replaces old ones. The
documents are already indexed (15 chunks). Do not re-run workflow 01
without deleting old chunks first, or answers will use duplicates.
After editing a document (edit the **Load RAG documents** Code node
and keep `rag/*.md` in sync), delete its chunks, then re-run once:

```sql
delete from public.documents
where metadata->>'document_name' = 'Sales and Returns Policy';
-- or wipe all chunks:  delete from public.documents;
```

## 5. Test questions (expected answers)

1. **What were gross sales and net sales last month?**
   November 2026: gross EGP 3,077,000, net **EGP 2,914,810**,
   119 orders.
2. **Compare net sales of October and November 2026, with the weekly
   trend.** EGP 2,553,870 -> EGP 2,914,810, growth **+14.13%**.
3. **What are the top 5 products by net sales in November 2026?**
   iPhone 15 first, EGP 389,310 net.
4. **Which sales channel had higher net sales in November 2026, and
   what is its share of the total?** Online, EGP 1,706,980 =
   **58.56%**.
5. **How many orders were there in November 2026, and what is the
   average order value?** 119 orders, **EGP 24,494.20**.
6. **Who are the top 5 customers by net sales in November 2026?**
   Mona Mansour first, EGP 190,490.
7. **What is the returns value in November 2026, and what is our
   returns policy?** EGP 89,340 (database) + 14-day returns, 30-day
   manufacturing defects, refunds in 3-7 business days (document,
   cited).
8. **And compare it with the previous month.** (same chat) Returns
   EGP 73,050 (October) -> EGP 89,340 (November), +22.3%.

Arabic questions get Arabic answers; questions 6-8 and the extra
tests were verified in Arabic. Extra tests: August 2026 (no sales —
must say so, not claim a connection failure); employee salaries (not
in company data — must not invent); delete November orders (must
refuse — read-only). Full record: `verification/expected_answers.md`.

## 6. Troubleshooting

- **Workflow missing / empty n8n**: wrong Docker container. Stop it,
  start the container that holds your workflows, reopen
  `http://localhost:5678`. Do not delete containers.
- **Model dropdown empty / "not supported"**: use the Expression
  workaround in section 3.
- **503 high demand / very slow answer**: free-tier queue. Wait a
  minute, retry once. The database tools answer in under a second;
  the model writing the answer is the slow part.
- **400 "function call turn" error on a follow-up**: conversation
  history was cut badly. Confirm Simple Memory window is 12 and start
  a fresh chat session, then ask the pair of questions again.
- **"permission denied for table documents 403"** during indexing:
  run `sql/05_grant_service_role_access.sql`, confirm the Supabase
  API credential uses the service_role/secret key, re-run once.
- **Dimension mismatch**: run `sql/04_fix_embedding_dimensions.sql`,
  set both embeddings nodes to `models/gemini-embedding-001`, delete
  all `documents` rows if any exist, re-index once.
- **Postgres cannot connect**: use the transaction pooler (6543), not
  the direct host (5432, IPv6-only).
- **SSL certificate not trusted**: SSL = Require plus the Supabase CA
  certificate in the CA Certificate field (section 2B). Never disable
  SSL.
- **Text splitter will not connect**: set Default Data Loader
  **Text Splitting = Custom** first; the splitter port only exists in
  Custom mode.
- **Knowledge base returns nothing**: workflow 01 has not run, or
  `documents` is empty. Check Table Editor before re-running, and
  delete old chunks first if rows already exist.
- **UI will not connect / empty lists**: run `sql/06_ui_access.sql`
  (8 policies), and use the publishable key in the UI, not the
  secret key.
