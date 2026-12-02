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