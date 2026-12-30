-- ============================================================================
-- 05_grant_service_role_access.sql - Madar Electronics
-- One-time patch: grant the Supabase service_role access to the project
-- tables. Run this ONCE in the Supabase SQL Editor, then re-run the n8n
-- indexing workflow.
-- ----------------------------------------------------------------------------
-- Why: the project was created with "Grant API access to new tables
-- automatically" unchecked, so tables created in the SQL Editor received no
-- API-role privileges. The n8n Supabase Vector Store node connects with the
-- service_role key and failed with:
--   Error inserting: permission denied for table documents (403)
-- The service_role bypasses row level security, but it still needs table
-- privileges. This patch grants them for the project tables only.
-- The service_role key must stay server-side (n8n Credentials) and must
-- never be exposed in a browser app or committed to a repository.
-- ============================================================================

begin;

grant select, insert, update, delete
  on table public.customers,
           public.products,
           public.orders,
           public.order_items,
           public.documents
  to service_role;

grant usage, select
  on all sequences in schema public
  to service_role;

grant execute
  on function public.match_documents(vector, integer, jsonb)
  to service_role;

commit;

-- Verification: privileges held by service_role on the documents table.
select grantee, privilege_type
from information_schema.role_table_grants
where table_schema = 'public'
  and table_name = 'documents'
  and grantee = 'service_role'
order by privilege_type;
