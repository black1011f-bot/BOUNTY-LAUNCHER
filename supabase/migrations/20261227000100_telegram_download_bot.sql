-- Защищённое хранилище Telegram file_id для выдачи сборок BOUNTY.
-- Доступ к этим таблицам есть только у серверной роли Supabase.

create table if not exists public.telegram_download_bot_config (
  id boolean primary key default true check (id = true),
  setup_code_hash text not null,
  owner_chat_id bigint,
  setup_completed_at timestamptz,
  created_at timestamptz not null default now()
);

create table if not exists public.telegram_download_files (
  product_key text primary key check (product_key in ('client', 'launcher')),
  file_id text not null,
  file_unique_id text,
  file_name text not null,
  file_size bigint,
  mime_type text,
  updated_by bigint not null,
  updated_at timestamptz not null default now()
);

create table if not exists public.telegram_download_updates (
  update_id bigint primary key,
  processed_at timestamptz not null default now()
);

alter table public.telegram_download_bot_config enable row level security;
alter table public.telegram_download_files enable row level security;
alter table public.telegram_download_updates enable row level security;

revoke all on table public.telegram_download_bot_config from public, anon, authenticated;
revoke all on table public.telegram_download_files from public, anon, authenticated;
revoke all on table public.telegram_download_updates from public, anon, authenticated;

grant all on table public.telegram_download_bot_config to service_role;
grant all on table public.telegram_download_files to service_role;
grant all on table public.telegram_download_updates to service_role;

insert into public.telegram_download_bot_config (id, setup_code_hash)
values (true, '38b68309d9f69a2d179df670a69b708506dd3350885e9d4bca313f478fdf6470')
on conflict (id) do nothing;
