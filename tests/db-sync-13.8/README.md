# Explorer v1 with cardano-db-sync 13.8.0.0

## Run the regression tests

From the repository root, use Docker Compose and Python 3.8+ with the standard library.
The test project starts a disposable PostgreSQL 17 database in memory and builds
the API from the current checkout. It publishes only the HTTP port on loopback.
The script waits for the API to start.

```sh
docker compose -p explorer-138-tests -f tests/db-sync-13.8/compose.yaml up -d --build
python3 tests/db-sync-13.8/test_api.py http://127.0.0.1:49851
docker compose -p explorer-138-tests -f tests/db-sync-13.8/compose.yaml down
```

With Compose 1.29, use `docker-compose` in place of `docker compose`.
Run `down` before rerunning with a changed fixture.

The fixture models the subset of schema 16.52.6 used by these queries, with simplified
column types and two synthetic transactions. It exercises spending, redeemers, metadata,
minting, burning, multi-asset filters, pagination and network parameters.
Use this fixture only through the test project. The API connects as a read-only role.
Performance on a full chain depends on the data and indexes in the target database.

## Use an existing database

The API expects the full history layout with `tx_out.address`, `tx_out.payment_cred`,
`tx_in` and the multi-asset tables. The API does not run schema migrations.
Give it a dedicated role with SELECT access to the db-sync tables.

Build the image from the repository root. Copy `config/explorer-api.conf` outside
the checkout and set the JDBC URL, user and password there. Use a database hostname
reachable on the shared Docker network. Make the file readable by container UID 65534.

```sh
docker build -f modules/api/Dockerfile -t explorer-api:db-sync-13.8.0.0 .
docker run --rm --network "$DB_NETWORK" -p 127.0.0.1:8081:8081 \
  --mount "type=bind,source=$EXPLORER_CONFIG,target=/etc/explorer-api.conf,readonly" \
  explorer-api:db-sync-13.8.0.0
```

Set `DB_NETWORK` to the existing Docker network name and `EXPLORER_CONFIG` to
the absolute path of your config file. The sample enables an optional
`http.path-prefix` alias for mainnet. Omit it to serve only the original routes.

```sh
curl -fsS http://127.0.0.1:8081/v1/blocks/bestBlock
curl -fsS http://127.0.0.1:8081/cardano/mainnet/v1/networkParams
```

## v1 conventions

- `transactions/byBlockHeight` takes the `blockId` returned by `blocks/bestBlock`.
- For multiple metadata labels, v1 returns the row with the smallest database ID.
- Redeemer `fee` and `scriptHash` can be null. Hash strings use hexadecimal.
- `networkParams` retains the existing frontend placeholders for `costModels`.
  Use an authoritative protocol parameter source for script evaluation.
