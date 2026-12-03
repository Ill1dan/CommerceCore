# Changelog

## Unreleased

### Added

- Documented the relational design for carts, orders, stock reservations, and administrative adjustments, including checkout retry rules and concurrency test scenarios.

## [0.1.0] - 2026-12-03

### Added

- Documented the first-release scope and acceptance criteria for checkout, inventory reservations, and order processing.
- Documented the modular monolith architecture, including module ownership, transaction boundaries, and database environments.
- Added Python project metadata and declared Python 3.13 as the supported minor series.
- Added local Ruff lint and formatting checks for the Python package and documented how to run them.
- Added settings validation for the five supported CommerceCore environments, with regression tests for accepted, missing, and misspelled values.
- Added separate database URL settings for the application and migrations. Each process requires its own URL and masks it in settings representations and default JSON output.
- Added a local PostgreSQL 17 development service with a configurable loopback port, persistent volume, and readiness check.
- Added a disposable PostgreSQL 17 test cluster that provisions its restricted application login on first startup. An opt-in integration test checks the database name, authenticated login, and role attributes over TCP.
- Added asyncpg for application access and Psycopg 3 for migrations. Verified local PostgreSQL connections with each driver's designated role.

### Security

- The live database identity test now reports connection failures without including Psycopg connection arguments in the pytest traceback.
