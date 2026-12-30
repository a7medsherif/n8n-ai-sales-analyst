# AI Sales Analyst — Madar Electronics

An n8n AI agent that answers sales questions from a Supabase database
and company policies from indexed documents.

Built as the final project of the Mazen Analytics n8n course: an AI
sales analyst for a fictional Egyptian electronics retailer. A manager
asks questions in English or Arabic, and the agent answers numbers from
the database and policies from the documents (RAG), always naming the
source.

**Status:** core complete and verified (2026-12-30). All 8 acceptance
questions passed against SQL reference answers, plus extra behaviour
tests (including the connection-failure test on 2026-12-29) and a
live new-order proof. Screenshots are in `docs/screenshots/`. The demo
video (3:57, full screen, no narration) is
`video/ai-sales-analyst-demo.mp4`. This is a course project with fake
sample data, not client work.

## How it works

- **Simple UI** (`ui/index.html`): view customers, products and
  orders; add a new order. One HTML file, no build step.
- **Supabase**: customers, products, orders, order_items, plus the
  RAG `documents` table. Seven read-only SQL metric functions
  calculate every sales number.
- **n8n agent** (`n8n/02_sales_agent_chat.json`): Chat Trigger, AI
  Agent, Simple Memory (window 12), 7 fixed read-only database
  tools, and a `company_knowledge_base` RAG tool. Numbers come from
  database tools only; policies come from documents with the source
  cited; combined questions use both. Delete/modify requests are
  refused.
- **Indexing** (`n8n/01_index_documents.json`): a separate manual
  workflow that chunks and embeds the 3 company documents into
  Supabase. It is not wired to the chat workflow; they meet in the
  `documents` table.

Verified highlights: November 2026 net sales EGP 2,914,810 (119
orders); October to November growth +14.13%; online channel share
58.56%; returns EGP 89,340 with the 14/30-day policy cited; a new
order added in the UI moved December 2026 net sales in the agent's
answer from EGP 0 to EGP 44,999.

## Run it

Free tiers only: Supabase Free, Gemini API free tier, local n8n.
Models: chat `models/gemini-helium`, embeddings
`models/gemini-embedding-001`.

1. Run `sql/01` to `sql/06` in order in the Supabase SQL Editor
   (`sql/00` is an optional destructive reset).
2. Import both workflows from `n8n/` into n8n.
3. Create the three credentials yourself — Gemini API key, Postgres
   (Supabase transaction pooler, SSL Require + CA certificate), and
   Supabase API (service_role key). No secrets are in this repo.
4. Run workflow 01 once to index the documents. Do not re-run it
   without deleting old chunks first.
5. Open workflow 02 chat and ask. Open `ui/index.html` and connect
   with the publishable key to add orders.

## Screenshots

![n8n workflows](docs/screenshots/01-n8n-workflows.png)

![UI orders](docs/screenshots/02-ui-orders.png)

![Chat sales answer](docs/screenshots/07-chat-sales-answer.png)

![Chat returns and policy answer](docs/screenshots/08-chat-returns-policy.png)
![Supabase orders table](docs/screenshots/05-supabase-orders.png)
![SQL metric result](docs/screenshots/06-supabase-sql-summary.png)

More screenshots (customers, products, Supabase table and SQL
result) are in [`docs/screenshots/`](docs/screenshots/).

Full guide: [`n8n/README.md`](n8n/README.md) ·
Project documentation: [`docs/PROJECT_DOCUMENTATION.md`](docs/PROJECT_DOCUMENTATION.md) ·
Verification: [`verification/expected_answers.md`](verification/expected_answers.md)

## Repository map

| Path | Contents |
|---|---|
| `sql/` | Schema, metric functions, seed data, and patches 04-06 |
| `rag/` | Company overview, sales/returns policy, metrics dictionary |
| `n8n/` | Indexing + chat workflow JSON (no secrets) and run guide |
| `ui/` | Single-file browser UI |
| `data/` | Deterministic seed-data generator |
| `verification/` | Reference answers and test record |
| `docs/` | Full project documentation and video script |
| `video/` | Demo walkthrough (3:57, no narration) |
