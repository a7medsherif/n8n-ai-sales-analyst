-- ============================================================================
-- 02_metrics.sql - Read-only sales metrics
-- Madar Electronics | AI Sales Analyst - Phase 1
-- ----------------------------------------------------------------------------
-- Definitions (match rag/03_metrics_dictionary.md exactly):
--   Gross sales = SUM(quantity x unit_price) over counted orders
--   Net sales = gross - discounts - returns (no tax, EGP)
--   Average order value = net sales / counted order count
--   Sales growth = (current - previous) / previous x 100
--   Cancelled orders are always excluded; returns are deducted
--   from the original order. Every function takes an inclusive
--   [p_from, p_to] date range in Africa/Cairo and is read-only.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- Base view: one row per counted order with its totals
-- (aggregating items first prevents sales double-counting on the join)
-- ----------------------------------------------------------------------------
create or replace view public.v_order_totals as
select
    o.id                                            as order_id,
    o.customer_id,
    o.order_date,
    (o.order_date at time zone 'Africa/Cairo')::date as order_day,
    o.channel,
    o.branch,
    sum(oi.quantity * oi.unit_price)                as gross_amount,
    sum(oi.discount_amount)                         as discount_amount,
    sum(oi.return_amount)                           as return_amount,
    sum(oi.quantity * oi.unit_price)
        - sum(oi.discount_amount)
        - sum(oi.return_amount)                     as net_amount
from public.orders o
join public.order_items oi on oi.order_id = o.id
where o.status <> 'cancelled'          -- always exclude cancelled
group by o.id, o.customer_id, o.order_date, o.channel, o.branch;

comment on view public.v_order_totals is 'Totals per counted (non-cancelled) order: gross/discount/return/net in EGP';

-- ----------------------------------------------------------------------------
-- Period summary: gross, discounts, returns, net, order count, AOV
-- Example: select * from sales_summary('2026-11-01', '2026-11-30');
-- A period with no sales returns zeros (not a connection error).
-- ----------------------------------------------------------------------------
create or replace function public.sales_summary (p_from date, p_to date)
returns table (
    period_from     date,
    period_to       date,
    currency        text,
    gross_sales     numeric,
    total_discounts numeric,
    total_returns   numeric,
    net_sales       numeric,
    order_count     bigint,
    avg_order_value numeric
)
language sql
stable
as $$
    select
        p_from,
        p_to,
        'EGP',
        coalesce(round(sum(gross_amount), 2), 0),
        coalesce(round(sum(discount_amount), 2), 0),
        coalesce(round(sum(return_amount), 2), 0),
        coalesce(round(sum(net_amount), 2), 0),
        count(*),
        case when count(*) = 0 then 0
             else round(sum(net_amount) / count(*), 2) end
    from public.v_order_totals
    where order_day between p_from and p_to;
$$;

comment on function public.sales_summary is 'Sales summary for a period: gross/discount/returns/net/order count/AOV (EGP)';

-- ----------------------------------------------------------------------------
-- Compare a month with the previous month, with growth percent
-- Example: select * from month_comparison('2026-11-01');
-- If previous-month sales are zero: growth_percent = NULL (not computable)
-- ----------------------------------------------------------------------------
create or replace function public.month_comparison (p_month date)
returns table (
    current_month   date,
    previous_month  date,
    current_net     numeric,
    previous_net    numeric,
    difference      numeric,
    growth_percent  numeric,
    current_orders  bigint,
    previous_orders bigint
)
language sql
stable
as $$
    with cur as (
        select * from public.sales_summary(
            date_trunc('month', p_month)::date,
            (date_trunc('month', p_month) + interval '1 month - 1 day')::date)
    ),
    prev as (
        select * from public.sales_summary(
            (date_trunc('month', p_month) - interval '1 month')::date,
            (date_trunc('month', p_month) - interval '1 day')::date)
    )
    select
        date_trunc('month', p_month)::date,
        (date_trunc('month', p_month) - interval '1 month')::date,
        cur.net_sales,
        prev.net_sales,
        round(cur.net_sales - prev.net_sales, 2),
        case when prev.net_sales = 0 then null
             else round((cur.net_sales - prev.net_sales) / prev.net_sales * 100, 2) end,
        cur.order_count,
        prev.order_count
    from cur, prev;
$$;

comment on function public.month_comparison is 'Net sales of a month vs previous month and growth percent (NULL if previous is zero)';

-- ----------------------------------------------------------------------------
-- Weekly trend inside a period (weeks start on Monday)
-- Example: select * from weekly_trend('2026-10-01', '2026-11-30');
-- ----------------------------------------------------------------------------
create or replace function public.weekly_trend (p_from date, p_to date)
returns table (
    week_start  date,
    net_sales   numeric,
    gross_sales numeric,
    order_count bigint
)
language sql
stable
as $$
    select
        date_trunc('week', order_day)::date as week_start,
        round(sum(net_amount), 2),
        round(sum(gross_amount), 2),
        count(*)
    from public.v_order_totals
    where order_day between p_from and p_to
    group by date_trunc('week', order_day)::date
    order by 1;
$$;

comment on function public.weekly_trend is 'Weekly net and gross sales inside a period (weeks start Monday)';

-- ----------------------------------------------------------------------------
-- Top products by net sales inside a period
-- Example: select * from top_products('2026-11-01', '2026-11-30', 5);
-- ----------------------------------------------------------------------------
create or replace function public.top_products (
    p_from  date,
    p_to    date,
    p_limit integer default 5
)
returns table (
    product_id    bigint,
    product_name  text,
    category      text,
    units_sold    bigint,
    gross_sales   numeric,
    net_sales     numeric
)
language sql
stable
as $$
    select
        p.id,
        p.name,
        p.category,
        sum(oi.quantity),
        round(sum(oi.quantity * oi.unit_price), 2),
        round(sum(oi.quantity * oi.unit_price
                  - oi.discount_amount - oi.return_amount), 2)
    from public.orders o
    join public.order_items oi on oi.order_id = o.id
    join public.products p     on p.id = oi.product_id
    where o.status <> 'cancelled'
      and (o.order_date at time zone 'Africa/Cairo')::date between p_from and p_to
    group by p.id, p.name, p.category
    order by 6 desc
    limit p_limit;
$$;

comment on function public.top_products is 'Top products by net sales inside a period';

-- ----------------------------------------------------------------------------
-- Net sales per sales channel and its share of total net
-- Example: select * from channel_sales('2026-11-01', '2026-11-30');
-- ----------------------------------------------------------------------------
create or replace function public.channel_sales (p_from date, p_to date)
returns table (
    channel       text,
    net_sales     numeric,
    gross_sales   numeric,
    order_count   bigint,
    share_percent numeric
)
language sql
stable
as $$
    with per_channel as (
        select
            channel,
            sum(net_amount)   as net,
            sum(gross_amount) as gross,
            count(*)          as orders
        from public.v_order_totals
        where order_day between p_from and p_to
        group by channel
    )
    select
        channel,
        round(net, 2),
        round(gross, 2),
        orders,
        case when sum(net) over () = 0 then 0
             else round(net / sum(net) over () * 100, 2) end
    from per_channel
    order by net desc;
$$;

comment on function public.channel_sales is 'Net sales per channel (branch/online) and share of total';

-- ----------------------------------------------------------------------------
-- Top customers by net sales inside a period (grouped by customer_id, not name)
-- Example: select * from top_customers('2026-11-01', '2026-11-30', 5);
-- ----------------------------------------------------------------------------
create or replace function public.top_customers (
    p_from  date,
    p_to    date,
    p_limit integer default 5
)
returns table (
    customer_id   bigint,
    customer_name text,
    city          text,
    order_count   bigint,
    net_sales     numeric
)
language sql
stable
as $$
    select
        c.id,
        c.full_name,
        c.city,
        count(*),
        round(sum(v.net_amount), 2)
    from public.v_order_totals v
    join public.customers c on c.id = v.customer_id
    where v.order_day between p_from and p_to
    group by c.id, c.full_name, c.city
    order by 5 desc
    limit p_limit;
$$;

comment on function public.top_customers is 'Top customers by net sales inside a period (grouped by customer_id)';

-- ----------------------------------------------------------------------------
-- Returns value inside a period and count of orders with returns
-- Example: select * from returns_summary('2026-11-01', '2026-11-30');
-- ----------------------------------------------------------------------------
create or replace function public.returns_summary (p_from date, p_to date)
returns table (
    period_from          date,
    period_to            date,
    currency             text,
    total_returns        numeric,
    orders_with_returns  bigint,
    returns_share_of_gross_percent numeric
)
language sql
stable
as $$
    select
        p_from,
        p_to,
        'EGP',
        coalesce(round(sum(return_amount), 2), 0),
        count(*) filter (where return_amount > 0),
        case when coalesce(sum(gross_amount), 0) = 0 then 0
             else round(sum(return_amount) / sum(gross_amount) * 100, 2) end
    from public.v_order_totals
    where order_day between p_from and p_to;
$$;

comment on function public.returns_summary is 'Total returns value inside a period and its share of gross sales';

-- ----------------------------------------------------------------------------
-- Read permissions via the Supabase API (RPC) - sample fake data.
-- Security note: in a real system restrict these; do not grant to anon.
-- Agent data tools are read-only: no update or delete functions here.
-- ----------------------------------------------------------------------------
grant select on public.v_order_totals to anon, authenticated;
grant execute on function public.sales_summary(date, date)          to anon, authenticated;
grant execute on function public.month_comparison(date)             to anon, authenticated;
grant execute on function public.weekly_trend(date, date)           to anon, authenticated;
grant execute on function public.top_products(date, date, integer)  to anon, authenticated;
grant execute on function public.channel_sales(date, date)          to anon, authenticated;
grant execute on function public.top_customers(date, date, integer) to anon, authenticated;
grant execute on function public.returns_summary(date, date)        to anon, authenticated;
