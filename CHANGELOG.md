# Changelog

## Unreleased

### Added

- Documented the first-release scope and acceptance criteria for checkout, inventory reservations, and order processing.
- Documented the modular monolith architecture, including module ownership, transaction boundaries, and database environments.
- Added Python project metadata and declared Python 3.13 as the supported minor series.
- Added local Ruff lint and formatting checks for the Python package and documented how to run them.
- Added settings validation for the five supported CommerceCore environments, with regression tests for accepted, missing, and misspelled values.
- Added separate database URL settings for the application and migrations. Each process requires its own URL and masks it in settings representations and default JSON output.
