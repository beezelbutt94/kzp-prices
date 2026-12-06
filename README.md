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

## Бърз старт на български

Нужен е Python 3.11 или по-нов. Командата по-долу работи без интернет и преобразува примерния архив в JSON Lines:

```sh
python3 -m kzp_prices examples/synthetic-kzp.zip --date 2026-12-01 > prices.jsonl
```

Данните в примера са измислени. За реален анализ изтеглете дневния ZIP от [„Колко струва“ (КЗП)](https://kolkostruva.bg/opendata), заменете името на файла и подайте датата на архива.

## Real snapshot example

On the [KZP archive for 1 December 2026](https://kolkostruva.bg/opendata_files/2026-12-01.zip), the parser exported **733,154 records across 10 supported retailers**. These are row counts, not counts of distinct products or stores.

| Retailer | Exported rows |
| --- | ---: |
| Billa | 175,273 |
| Kaufland | 142,300 |
| Lidl | 114,256 |
| Seven other retailers | 301,325 |
| **Total** | **733,154** |

The parser also reported **740 malformed CSV records** skipped in the Lidl member. That warning counts malformed CSV, not every possible reason a row may be skipped. The archive is not bundled with the tool.

To reproduce the breakdown, save that archive as `snapshot.zip`, run the first command, and continue only if it succeeds:

```sh
python3 -m kzp_prices snapshot.zip --date 2026-12-01 > prices.jsonl
python3 -c 'from collections import Counter; import json, sys; counts = Counter(json.loads(line)["chain"] for line in sys.stdin); print(counts.most_common()); print("Total:", sum(counts.values()))' < prices.jsonl
```

## Development

```sh
python3 -m unittest discover -s tests -v
```

See [CONTRIBUTING.md](CONTRIBUTING.md) to report a parsing issue or propose a change. The tool does not include Koshiyam's app, API, database, or internal store matching. The retailer mapping and store-label parsing were extracted from [Koshiyam](https://github.com/beezelbutt94/App/blob/fcce15172d108f9fc63cacc03e34165fbc7cf6fb/scrapers/koshiyam_scrapers/sources/kzp.py).

The code is available under the [MIT License](LICENSE). The synthetic example is not an official dataset.
