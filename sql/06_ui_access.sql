-- ============================================================================
-- 06_ui_access.sql - Madar Electronics
-- Access for the simple browser UI (ui/index.html). Run ONCE in the
-- Supabase SQL Editor before opening the UI.
-- ----------------------------------------------------------------------------
-- The UI runs in the browser, so it uses the publishable (anon) key only.
-- That key is safe to use in a browser ONLY because row level security
-- limits what it can do. This file:
--   * enables row level security on the four system tables,
--   * lets the anon role read and add customers, products, orders and
--     order items (what the UI needs),
--   * gives anon NO update and NO delete, and no access at all to the
--     documents table or the metric functions.
-- The service_role key used by n8n bypasses row level security and is
-- unaffected. The secret/service_role key must never be pasted into the UI.
-- This is sample data for a course project; a real system would put
-- the UI behind a login instead of open anon policies.
-- ============================================================================

begin;

alter table public.customers   enable row level security;
alter table public.products    enable row level security;
alter table public.orders      enable row level security;
alter table public.order_items enable row level security;

grant select, insert on table public.customers,
                              public.products,
                              public.orders,
                              public.order_items
  to anon;
grant usage, select on all sequences in schema public to anon;

drop policy if exists ui_read_customers   on public.customers;
drop policy if exists ui_add_customers    on public.customers;
drop policy if exists ui_read_products    on public.products;
drop policy if exists ui_add_products     on public.products;
drop policy if exists ui_read_orders      on public.orders;
drop policy if exists ui_add_orders       on public.orders;
drop policy if exists ui_read_order_items on public.order_items;
drop policy if exists ui_add_order_items  on public.order_items;

create policy ui_read_customers   on public.customers
  for select to anon using (true);
create policy ui_add_customers    on public.customers
  for insert to anon with check (true);
create policy ui_read_products    on public.products
  for select to anon using (true);
create policy ui_add_products     on public.products
  for insert to anon with check (true);
create policy ui_read_orders      on public.orders
  for select to anon using (true);
create policy ui_add_orders       on public.orders
  for insert to anon with check (true);
create policy ui_read_order_items on public.order_items
  for select to anon using (true);
create policy ui_add_order_items  on public.order_items
  for insert to anon with check (true);

commit;

-- Verification: the eight UI policies.
select tablename, policyname, cmd
from pg_policies
where schemaname = 'public' and policyname like 'ui_%'
order by tablename, policyname;
