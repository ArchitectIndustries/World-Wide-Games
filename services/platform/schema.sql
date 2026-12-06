-- Platform 2.0 / reference PostgreSQL schema, NOT applied to any database.
-- Authenticated principal maps to a player_id through an auth adapter.
-- This schema is for noncompetitive game saves only.
BEGIN;
CREATE TABLE IF NOT EXISTS platform_players (
  player_id uuid PRIMARY KEY,
  auth_issuer text NOT NULL,
  auth_subject text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (auth_issuer, auth_subject)
);
CREATE TABLE IF NOT EXISTS platform_save_slots (
  player_id uuid NOT NULL REFERENCES platform_players(player_id),
  game_id text NOT NULL CHECK (game_id ~ '^[a-z0-9][a-z0-9_-]{0,63}$'),
  slot text NOT NULL CHECK (slot ~ '^[A-Za-z0-9][A-Za-z0-9_-]{0,39}$'),
  revision bigint NOT NULL CHECK (revision BETWEEN 1 AND 9007199254740991),
  payload jsonb NOT NULL CHECK (jsonb_typeof(payload) = 'object'),
  updated_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (player_id, game_id, slot)
);
CREATE TABLE IF NOT EXISTS platform_save_requests (
  player_id uuid NOT NULL,
  game_id text NOT NULL,
  slot text NOT NULL,
  request_id text NOT NULL CHECK (request_id ~ '^[A-Za-z0-9][A-Za-z0-9_-]{15,79}$'),
  fingerprint text NOT NULL CHECK (fingerprint ~ '^[a-f0-9]{64}$'),
  result_revision bigint NOT NULL CHECK (result_revision BETWEEN 1 AND 9007199254740991),
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (player_id, game_id, slot, request_id),
  FOREIGN KEY (player_id, game_id, slot) REFERENCES platform_save_slots(player_id,game_id,slot)
);
COMMIT;
-- Production adapter: serialize all commits for a slot, including first write;
-- check idempotency before revision, persist save + response in a transaction.
-- Use a bounded retention policy, backups, authorization and rate limits.
-- This file intentionally contains no grants or public network endpoint.
