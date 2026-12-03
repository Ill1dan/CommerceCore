# CommerceCore

## Project objective

CommerceCore is an e-commerce backend for customers to place orders and for administrators to manage products and inventory. A successful checkout creates a pending order and reserves every item in it, even when customers compete for the same stock. If any item is unavailable, checkout creates no order and reserves no stock.

Simulated payment confirms a pending order. If the order is cancelled or its reservation expires first, its reserved stock becomes available again exactly once.

## Planned first release

CommerceCore will support one inventory pool and one currency.

| Area | First-release behavior |
|---|---|
| Catalog and carts | Customers can browse products by category, choose quantities, and manage their own carts. |
| Checkout | A successful checkout creates one pending order, records each item's quantity and purchase price, and reserves all requested stock. Competing checkouts cannot reserve the same unit. Retrying the same checkout request cannot create a second order. |
| Order lifecycle | Customers can view their own orders and cancel a pending order. Simulated payment confirms a pending order and consumes its reservation. Cancellation or expiry releases the reservation exactly once. |
| Inventory administration | Administrators can manage products and categories, record stock adjustments, inspect available quantities, and trace inventory movements. |
| Sales reporting | Administrators can see total sales from confirmed orders, calculated from the quantities and purchase prices recorded on those orders. |

Real payment processing, multi-warehouse fulfillment, multi-currency pricing, and advanced sales analytics are deferred.

## Local Python setup

On Windows, install Python 3.13 with the `py` launcher. From the repository root, run these commands in PowerShell to create a virtual environment and install CommerceCore in editable mode.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --editable .
```

Verify the installation from the same directory.

```powershell
.\.venv\Scripts\python.exe -I -c "import commercecore; from importlib.metadata import version; print(commercecore.__file__); print(version('commercecore'))"
```

The first line should point to `src\commercecore\__init__.py` inside your checkout. The second should match `[project].version` in `pyproject.toml`.

## Python quality checks

After completing the local Python setup, install the development tools from the repository root. Dependency groups require pip 25.1 or later.

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade "pip>=25.1"
.\.venv\Scripts\python.exe -m pip install --group dev
```

Run the test suite, then check the source and tests for lint and formatting issues.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check .\src .\tests
.\.venv\Scripts\python.exe -m ruff format --check .\src .\tests
```

Each command exits with code `0` on success.

## Environment selection

Set `COMMERCECORE_ENVIRONMENT` before loading application settings. Supported values are `development`, `testing`, `ci`, `staging`, and `production`. A missing or unsupported value raises a validation error.

For local development in PowerShell:

```powershell
$env:COMMERCECORE_ENVIRONMENT = "development"
```

See [.env.example](.env.example) for the local database variable names and URL formats. Set `COMMERCECORE_DATABASE_URL` in the application process and `COMMERCECORE_MIGRATION_DATABASE_URL` in the migration process. Both URLs target the same database using separate credentials. The settings classes read process environment variables; the example file is a reference.

## Local PostgreSQL

Start Docker Desktop with the Linux engine running. Complete the Python setup and install the development dependency group, then run the following commands from the repository root in PowerShell.

### First-time private configuration

Create each missing file once. The development and test bootstrap passwords are generated separately. The test application password is shared by the test cluster's initialization script and the live identity check.

```powershell
if (-not (Test-Path -LiteralPath '.env')) {
    .\.venv\Scripts\python.exe -c "from pathlib import Path; import secrets; f = Path('.env').open('x', encoding='ascii'); f.write('COMMERCECORE_LOCAL_POSTGRES_PASSWORD=' + secrets.token_urlsafe(32) + '\n'); f.close()"
}

if (-not (Test-Path -LiteralPath '.env.test')) {
    .\.venv\Scripts\python.exe -c "from pathlib import Path; import secrets; f = Path('.env.test').open('x', encoding='ascii'); f.write('COMMERCECORE_TEST_POSTGRES_PASSWORD=' + secrets.token_urlsafe(32) + '\n'); f.close()"
}

New-Item -ItemType Directory -Force -Path .\.secrets | Out-Null
if (-not (Test-Path -LiteralPath '.secrets/test-app-password')) {
    .\.venv\Scripts\python.exe -c "from pathlib import Path; import secrets; f = Path('.secrets/test-app-password').open('x', encoding='ascii'); f.write(secrets.token_urlsafe(32)); f.close()"
}
```

Keep these files private. If you already use a root `.env`, ensure it contains `COMMERCECORE_LOCAL_POSTGRES_PASSWORD`. A development cluster with an existing volume retains its initialized database password.

### Start and inspect the services

```powershell
docker compose --env-file .env up --detach --wait --wait-timeout 90 db
docker compose -f compose.test.yaml --env-file .env.test up --detach --wait --wait-timeout 90 test-db

docker compose --env-file .env port db 5432
docker compose -f compose.test.yaml --env-file .env.test port test-db 5432
```

| Service | Database | Default Windows endpoint | Storage |
|---|---|---|---|
| `db` | `commercecore` | `127.0.0.1:5432` | Named Docker volume |
| `test-db` | `commercecore_test` | `127.0.0.1:15433` | Memory-backed; initialized again after a stop |

If Windows cannot bind development port `5432`, add `COMMERCECORE_LOCAL_POSTGRES_PORT=15432` to `.env` and rerun the development startup command. Use the published port in host-side connection URLs. Development runtime and migration roles require separate provisioning. The test service automatically provisions `commercecore_test_app`.

### Run the live database identity check

With the test service healthy, run:

```powershell
.\.venv\Scripts\python.exe -I -c "import os, sys, pytest; from pathlib import Path; os.environ['COMMERCECORE_RUN_LOCAL_DB_TESTS'] = '1'; os.environ['COMMERCECORE_TEST_APP_PASSWORD'] = Path('.secrets/test-app-password').read_text(encoding='utf-8'); sys.exit(pytest.main(['-q', 'tests/integration/test_postgres_identity.py']))"
```

Expect `1 passed`. The test connects through the Windows loopback port and checks the database name, authenticated login, and role privileges. The ordinary pytest run skips this live check unless explicitly enabled. If you override the test port, set `COMMERCECORE_TEST_POSTGRES_PORT` in the PowerShell session used for both Compose and pytest.
