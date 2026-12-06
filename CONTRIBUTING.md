# Contributing

Start by running the [sample and tests](README.md). If an actual KZP snapshot differs, report its date, the retailer filename, what you expected, and the smallest synthetic row or header that reproduces the problem. A tiny example is easier to review than a full daily archive.

For a proposed fix, add a regression test with synthetic data, run the tests, and describe who benefits from the change. Use a pull request from your fork. A maintainer reviews each change before it is merged. No Koshiyam accounts or credentials are needed.

## Starter tasks

- **Report skipped rows.** Add an optional stderr summary by retailer and reason so analysts can detect ingestion gaps without changing JSON Lines output. Test counts for short rows, missing product names, and rejected prices.
- **Export standard CSV.** Add a CSV output option with a documented, fixed column order. Test that quoted Bulgarian product names and leading zeros survive just as they do in JSON Lines.
- **Create a real consumer example.** Write a short example that compares one product across two snapshot dates without mixing retailer codes or losing decimal precision. Use locally supplied input and a reproducible synthetic walkthrough.
