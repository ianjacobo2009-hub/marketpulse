-- Market Pulse: one row per signed-in person, holding their daily-email choice.
create table if not exists public.subscriptions (
  user_id     uuid primary key references auth.users (id) on delete cascade,
  email       text not null,
  daily_email boolean not null default false,
  lang        text not null default 'en' check (lang in ('en', 'es')),
  last_sent   date,
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now()
);

alter table public.subscriptions enable row level security;

-- People can see and change only their own row. The sender job uses the secret key, which bypasses RLS.
create policy "read own" on public.subscriptions for select to authenticated using (user_id = (select auth.uid()));
create policy "insert own" on public.subscriptions for insert to authenticated with check (user_id = (select auth.uid()));
create policy "update own" on public.subscriptions for update to authenticated
  using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));
create policy "delete own" on public.subscriptions for delete to authenticated using (user_id = (select auth.uid()));

-- The email always comes from the account itself, so nobody can sign up someone else's address,
-- and only the sender job (service role) may change last_sent.
create or replace function public.subscriptions_guard() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  if coalesce(auth.role(), '') <> 'service_role' then
    new.email := (select u.email from auth.users u where u.id = new.user_id);
    if new.email is null then raise exception 'unknown user'; end if;
    if tg_op = 'UPDATE' then new.last_sent := old.last_sent; else new.last_sent := null; end if;
  end if;
  new.updated_at := now();
  return new;
end $$;

drop trigger if exists subscriptions_guard on public.subscriptions;
create trigger subscriptions_guard before insert or update on public.subscriptions
  for each row execute function public.subscriptions_guard();

revoke all on public.subscriptions from anon;
grant select, insert, update, delete on public.subscriptions to authenticated;
grant select, insert, update, delete on public.subscriptions to service_role;
