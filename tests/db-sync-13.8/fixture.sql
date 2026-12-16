-- Only for a disposable PostgreSQL 17 database. This is the subset of db-sync
-- 13.8 read by these tests, with domains reduced to their underlying types.
\set ON_ERROR_STOP on
BEGIN;
SET LOCAL search_path = pg_catalog, public;
DO $$
BEGIN
    IF EXISTS (SELECT FROM pg_class WHERE relnamespace = 'public'::regnamespace) THEN
        RAISE EXCEPTION 'Explorer tests require an empty public schema';
    END IF;
END $$;
SET LOCAL search_path = public, pg_catalog;

CREATE TABLE meta (start_time timestamp, network_name text);
CREATE TABLE epoch_param (
    epoch_no integer, protocol_major integer, protocol_minor integer, decentralisation double precision,
    extra_entropy bytea, max_bh_size integer, max_block_size integer, max_tx_size integer,
    min_fee_b integer, min_fee_a integer, min_utxo_value numeric, key_deposit numeric,
    pool_deposit numeric, min_pool_cost numeric, max_epoch integer, optimal_pool_count integer,
    influence double precision, monetary_expand_rate double precision, treasury_growth_rate double precision,
    coins_per_utxo_size numeric, cost_model_id bigint, price_step double precision, price_mem double precision,
    max_tx_ex_steps numeric, max_tx_ex_mem numeric, max_block_ex_steps numeric, max_block_ex_mem numeric,
    max_val_size integer, collateral_percent integer, max_collateral_inputs integer
);
INSERT INTO meta VALUES ('2017-09-23 21:44:51', 'mainnet');
INSERT INTO epoch_param VALUES (
    1, 11, 0, 0, NULL, 1100, 90112, 16384, 155381, 44, 0, 2000000, 500000000, 170000000,
    18, 500, 0.3, 0.003, 0.2, 4310, NULL, 0.0000721, 0.0577, 10000000000, 16500000,
    20000000000, 72000000, 5000, 150, 3
);

CREATE TABLE slot_leader (id bigint PRIMARY KEY, hash bytea, pool_hash_id bigint, description text);
CREATE TABLE block (
    id bigint PRIMARY KEY, hash bytea, block_no integer, epoch_no integer,
    slot_no bigint, slot_leader_id bigint, tx_count bigint, time timestamp
);
CREATE TABLE tx (
    id bigint PRIMARY KEY, hash bytea, block_id bigint, block_index integer,
    size integer, invalid_before numeric(20,0), invalid_hereafter numeric(20,0)
);
-- There is no address_raw in the 13.8 snapshot.
CREATE TABLE tx_out (
    id bigint PRIMARY KEY, tx_id bigint, index smallint, address text,
    payment_cred bytea, value numeric(20,0), data_hash bytea, reference_script_id bigint
);
CREATE TABLE tx_in (
    id bigint PRIMARY KEY, tx_in_id bigint, tx_out_id bigint,
    tx_out_index smallint, redeemer_id bigint
);
CREATE TABLE datum (id bigint PRIMARY KEY, hash bytea, value jsonb, bytes bytea);
CREATE TABLE script (id bigint PRIMARY KEY, hash bytea);
CREATE TABLE redeemer_data (id bigint PRIMARY KEY, value jsonb, bytes bytea);
CREATE TYPE scriptpurposetype AS ENUM ('spend', 'mint', 'cert', 'reward', 'vote', 'propose', 'guard');
CREATE TABLE redeemer (
    id bigint PRIMARY KEY, tx_id bigint, unit_mem bigint, unit_steps bigint, fee numeric(20,0),
    purpose scriptpurposetype, index integer, script_hash bytea, redeemer_data_id bigint
);
CREATE TABLE tx_metadata (id bigint PRIMARY KEY, key numeric(20,0), json jsonb, bytes bytea, tx_id bigint);
CREATE TABLE multi_asset (id bigint PRIMARY KEY, policy bytea, name bytea);
CREATE TABLE ma_tx_out (id bigint PRIMARY KEY, quantity numeric(20,0), tx_out_id bigint, ident bigint);
CREATE TABLE ma_tx_mint (id bigint PRIMARY KEY, quantity numeric(20,0), tx_id bigint, ident bigint);

-- Two synthetic blocks. Transaction bb spends aa:0, burns 23 TEST and
-- creates two outputs at the same address. Only the first carries tokens.
INSERT INTO slot_leader VALUES (1, decode(repeat('99',28),'hex'), NULL, 'Fixture leader');
INSERT INTO block VALUES
    (11, decode(repeat('01',32),'hex'), 8, 1, 200, 1, 1, '2020-01-01 00:00:00'),
    (12, decode(repeat('02',32),'hex'), 9, 1, 220, 1, 1, '2020-01-01 00:00:20');
INSERT INTO tx VALUES
    (101, decode(repeat('aa',32),'hex'), 11, 0, 400, NULL, NULL),
    (102, decode(repeat('bb',32),'hex'), 12, 0, 700, 210, 230);
INSERT INTO datum VALUES
    (1, decode(repeat('ee',32),'hex'), '{"constructor":0,"fields":[]}', decode('d87980','hex'));
INSERT INTO script VALUES (1, decode(repeat('cc',28),'hex'));
INSERT INTO tx_out VALUES
    (201, 101, 0, 'addr1w8xvenxvenxvenxvenxvenxvenxvenxvenxvenxvenxvenqk3duvm',
     decode(repeat('cc',28),'hex'), 14200000, decode(repeat('ee',32),'hex'), NULL),
    (202, 102, 0, 'addr1v8wamhwamhwamhwamhwamhwamhwamhwamhwamhwamhwamhg5lzsj2',
     decode(repeat('dd',28),'hex'), 4000000, decode(repeat('ee',32),'hex'), 1),
    (203, 102, 1, 'addr1v8wamhwamhwamhwamhwamhwamhwamhwamhwamhwamhwamhg5lzsj2',
     decode(repeat('dd',28),'hex'), 10000000, NULL, NULL);
INSERT INTO redeemer_data VALUES (42, '{"int":42}', decode('182a','hex'));
INSERT INTO redeemer VALUES (1, 102, 300000, 9000000, NULL, 'spend', 0, NULL, 42);
INSERT INTO tx_in VALUES (1, 102, 101, 0, 1);

-- Insert labels out of order. v1 returns the row with the smallest id per transaction.
INSERT INTO tx_metadata VALUES
    (3, 5, '{"int":1}', decode('a10501','hex'), 102),
    (2, 674, '{"msg":["Fixture"]}', decode('a11902a2a1636d7367816746697874757265','hex'), 102),
    (1, 4, NULL, decode('a1046100','hex'), 101);
INSERT INTO multi_asset VALUES
    (1, decode(repeat('ab',28),'hex'), convert_to('TEST','UTF8')),
    (2, decode(repeat('cd',28),'hex'), convert_to('OTHER','UTF8')),
    (3, decode(repeat('ef',28),'hex'), convert_to('A.B','UTF8')),
    (4, decode(repeat('ff',28),'hex'), ''::bytea);
INSERT INTO ma_tx_mint VALUES (1, 123, 101, 1), (2, -23, 102, 1), (3, 7, 102, 2),
    (4, 3, 102, 3), (5, 4, 102, 4);
INSERT INTO ma_tx_out VALUES (1, 123, 201, 1), (2, 100, 202, 1), (3, 7, 202, 2),
    (4, 3, 202, 3), (5, 4, 202, 4);
-- The HTTP API only needs read access to the fixture.
CREATE ROLE explorer_test LOGIN PASSWORD 'test-only';
ALTER ROLE explorer_test SET default_transaction_read_only = on;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO explorer_test;
COMMIT;
