# Bulgarian Grocery Prices (KZP)

Turn a daily grocery-price archive from Bulgaria’s Commission for Consumer Protection (КЗП) into UTF-8 JSON Lines. The tool runs offline, with Python 3.11 or newer and no third-party packages, API keys, or database.

## Try it in one command

```sh
python3 -m kzp_prices examples/synthetic-kzp.zip --date 2026-12-01
```

The example is fictional. For real data, download a daily ZIP from [Колко струва](https://kolkostruva.bg/opendata) and supply its snapshot date. To keep only selected retailers, repeat `--chain` as needed.

```sh
python3 -m kzp_prices snapshot.zip --date 2026-12-01 --chain lidl --chain metro > prices.jsonl
```

Each line contains the snapshot date, retailer, product code and name, regular and promotional price, and store identifiers. Prices are decimal strings in EUR, not floating-point numbers. This preview targets the current UTF-8 EUR feed and does not convert historical BGN data. Blank, zero, or non-discount promotional prices become `null`. Product codes and settlement codes keep leading zeros.

Only recognized retailer CSVs in the documented column order are supported. Rows with missing names or invalid regular prices are skipped. Malformed CSV records are skipped and counted on stderr. The CLI reports unreadable files on stderr and exits nonzero. A later member can fail after earlier rows have been emitted, so only use the output after a successful exit.

## CSV export

```sh
python3 -m kzp_prices snapshot.zip --date 2026-12-01 --format csv > prices.csv
```

CSV is UTF-8 with one header, in this order: `snapshot_date`, `chain`,
`product_code`, `name`, `price_eur`, `promo_price_eur`,
`store_external_id`, `store_name`, `store_address`, `ekatte`.
Missing optional values are empty fields. Prices remain decimal strings in EUR.
When opening the file in a spreadsheet, import code columns as text to preserve
leading zeros. JSON Lines remains the default.

## Development

```sh
python3 -m unittest discover -s tests -v
```

See [CONTRIBUTING.md](CONTRIBUTING.md) to report a parsing issue or propose a change. The tool does not include Koshiyam's app, API, database, or internal store matching. The retailer mapping and store-label parsing were extracted from [Koshiyam](https://github.com/beezelbutt94/App/blob/fcce15172d108f9fc63cacc03e34165fbc7cf6fb/scrapers/koshiyam_scrapers/sources/kzp.py).

The code is available under the [MIT License](LICENSE). The synthetic example is not an official dataset.
