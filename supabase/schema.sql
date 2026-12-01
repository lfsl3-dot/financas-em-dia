-- Execute this script in Supabase SQL Editor (one time per project).
-- The application uses only the public anon/publishable key; RLS is the security boundary.

create table if not exists public.profiles (
    id uuid primary key references auth.users (id) on delete cascade,
    display_name text not null default '',
    created_at timestamptz not null default now(),
    constraint profiles_display_name_length check (char_length(display_name) <= 80)
);

create table if not exists public.categories (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users (id) on delete cascade,
    name text not null,
    kind text not null check (kind in ('income', 'expense')),
    color text not null default '#2E7D68',
    created_at timestamptz not null default now(),
    constraint categories_name_length check (char_length(name) between 2 and 40),
    constraint categories_color_format check (color ~ '^#[0-9A-Fa-f]{6}$'),
    constraint categories_unique_name_per_user unique (user_id, name)
);

create table if not exists public.transactions (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users (id) on delete cascade,
    category_id uuid not null references public.categories (id) on delete restrict,
    title text not null,
    amount numeric(11, 2) not null check (amount > 0 and amount <= 999999999.99),
    kind text not null check (kind in ('income', 'expense')),
    occurred_on date not null default current_date,
    notes text,
    created_at timestamptz not null default now(),
    constraint transactions_title_length check (char_length(title) between 2 and 80),
    constraint transactions_notes_length check (notes is null or char_length(notes) <= 250)
);

create index if not exists categories_user_id_idx on public.categories (user_id);
create index if not exists transactions_user_date_idx on public.transactions (user_id, occurred_on desc);
create index if not exists transactions_category_id_idx on public.transactions (category_id);

alter table public.profiles enable row level security;
alter table public.categories enable row level security;
alter table public.transactions enable row level security;

-- RLS controls rows; SQL grants authorize the authenticated role to reach these tables.
grant usage on schema public to authenticated;
grant select, insert, update, delete on public.profiles to authenticated;
grant select, insert, update, delete on public.categories to authenticated;
grant select, insert, update, delete on public.transactions to authenticated;

-- Profiles: users may read and edit only their own profile.
drop policy if exists "profiles_select_own" on public.profiles;
create policy "profiles_select_own" on public.profiles for select to authenticated
using (id = (select auth.uid()));
drop policy if exists "profiles_insert_own" on public.profiles;
create policy "profiles_insert_own" on public.profiles for insert to authenticated
with check (id = (select auth.uid()));
drop policy if exists "profiles_update_own" on public.profiles;
create policy "profiles_update_own" on public.profiles for update to authenticated
using (id = (select auth.uid())) with check (id = (select auth.uid()));

-- Categories: every operation is restricted to the authenticated owner.
drop policy if exists "categories_select_own" on public.categories;
create policy "categories_select_own" on public.categories for select to authenticated
using (user_id = (select auth.uid()));
drop policy if exists "categories_insert_own" on public.categories;
create policy "categories_insert_own" on public.categories for insert to authenticated
with check (user_id = (select auth.uid()));
drop policy if exists "categories_update_own" on public.categories;
create policy "categories_update_own" on public.categories for update to authenticated
using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));
drop policy if exists "categories_delete_own" on public.categories;
create policy "categories_delete_own" on public.categories for delete to authenticated
using (user_id = (select auth.uid()));

-- Transactions: ownership plus category ownership is checked by the database.
drop policy if exists "transactions_select_own" on public.transactions;
create policy "transactions_select_own" on public.transactions for select to authenticated
using (user_id = (select auth.uid()));
drop policy if exists "transactions_insert_own" on public.transactions;
create policy "transactions_insert_own" on public.transactions for insert to authenticated
with check (
    user_id = (select auth.uid())
    and exists (
        select 1 from public.categories c
        where c.id = category_id and c.user_id = (select auth.uid())
    )
);
drop policy if exists "transactions_update_own" on public.transactions;
create policy "transactions_update_own" on public.transactions for update to authenticated
using (user_id = (select auth.uid()))
with check (
    user_id = (select auth.uid())
    and exists (
        select 1 from public.categories c
        where c.id = category_id and c.user_id = (select auth.uid())
    )
);
drop policy if exists "transactions_delete_own" on public.transactions;
create policy "transactions_delete_own" on public.transactions for delete to authenticated
using (user_id = (select auth.uid()));
