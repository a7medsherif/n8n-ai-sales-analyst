-- ============================================================================
-- 00_reset.sql - Remove all Madar Electronics project objects
-- AI Sales Analyst (Mazen Analytics)
-- ----------------------------------------------------------------------------
-- Purpose: wipe the previous version of this project from Supabase so the
-- English version can be created cleanly. Run this ONCE, then run
-- 01_schema.sql, 02_metrics.sql and 03_seed.sql in order.
--
-- WARNING: this permanently drops the project's tables and ALL data in
-- them. That is intended here: the data is fake sample data and is fully
-- recreated by 03_seed.sql. Do not run this on a database with real data.
--
-- Safe to run even if some objects do not exist yet (IF EXISTS).
-- ============================================================================

begin;

-- Read-only metric functions (from 02_metrics.sql)
drop function if exists public.sales_summary(date, date)           cascade;
drop function if exists public.month_comparison(date)              cascade;
drop function if exists public.weekly_trend(date, date)            cascade;
drop function if exists public.top_products(date, date, integer)   cascade;
drop function if exists public.channel_sales(date, date)           cascade;
drop function if exists public.top_customers(date, date, integer)  cascade;
drop function if exists public.returns_summary(date, date)         cascade;

-- RAG search function (from 01_schema.sql). Its signature uses the
-- pgvector type, so guard it in case the extension is not installed.
do $$
begin
    drop function if exists public.match_documents(vector, integer, jsonb) cascade;
exception
    when others then
        raise notice 'match_documents not dropped (pgvector type missing?): %', sqlerrm;
end;
$$;

-- Base view (from 02_metrics.sql)
drop view if exists public.v_order_totals cascade;

-- Tables (children first; CASCADE also removes indexes and constraints)
drop table if exists public.order_items cascade;
drop table if exists public.orders      cascade;
drop table if exists public.products    cascade;
drop table if exists public.customers   cascade;
drop table if exists public.documents   cascade;

commit;

-- Note: the pgvector extension itself is left installed on purpose;
-- 01_schema.sql reuses it (create extension if not exists vector).
