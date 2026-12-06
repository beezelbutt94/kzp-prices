"""Offline reader for Bulgarian KZP grocery-price archives."""

from __future__ import annotations

import argparse
from collections.abc import Iterator
import csv
from datetime import date
from decimal import Decimal
import io
import json
from pathlib import Path
import re
import sys
import zipfile


def clean_name(name: str) -> str:
    return " ".join(name.replace(" ", " ").split()).strip(" ,;-")


CHAIN_FILE_PREFIXES: dict[str, tuple[str, ...]] = {
    "lidl": ("лидл", "lidl"),
    "metro": ("метро", "metro"),
    "kaufland": ("кауфланд", "kaufland"),
    "billa": ("билла", "billa"),
    "fantastico": ("фантастико", "fantastico"),  # two legal entities, one chain
    "tmarket": ("t market", "т маркет"),
    "cba": ("бурлекс (цба", "цба", "cba"),
    "minimart": ("минимарт", "minimart"),
    "patsoni": ("пацони",),
    "kome": ("коме сва",),
}


_STORE_RE = re.compile(r"^\s*(\d+)\s*[-–]?\s*(.*)$")


_LEADING_NUMBER_RE = re.compile(r"^\d+\s+(?=(град|гр|с|ул|бул|ж\.к|кв)\b)", re.IGNORECASE)


def chain_for_file(filename: str) -> str | None:
    base = filename.rsplit("/", 1)[-1].lower()
    for chain, prefixes in CHAIN_FILE_PREFIXES.items():
        if base.startswith(prefixes):
            return chain
    return None


def split_store(raw: str) -> tuple[str, str, str | None]:
    """'107 - София/бул. Райко Даскалов 2' -> ('107', 'София/бул. Райко Даскалов 2', 'бул. Райко Даскалов 2')."""
    raw = clean_name(raw)
    m = _STORE_RE.match(raw)
    external_id, rest = (m.group(1), m.group(2).strip()) if m else (raw, raw)
    address = None
    if "/" in rest:
        address = rest.split("/", 1)[1].strip()
    elif "," in rest:
        address = rest.split(",", 1)[1].strip()
    elif " - " in rest:  # "Ф13 - УЛ. ШИПЧЕНСКИ ПРОХОД №46", "БУРЛЕКС БАЛЧИК - УЛ. ХР.БОТЕВ 24"
        address = rest.split(" - ", 1)[1].strip()
    if address:
        address = _LEADING_NUMBER_RE.sub("", address) or None
    return external_id, rest or raw, address


_EXPECTED_COLUMNS = (
    "населено място", "търговски обект", "наименование на продукта",
    "код на продукта", "категория", "цена на дребно", "цена в промоция",
)
_PRICE = re.compile(r"(?:[0-9]+|[0-9]{1,3}(?: [0-9]{3})+)(?:[.,][0-9]{1,2})?(?:\s*(?:€|EUR))?", re.I)
_MAX_TOTAL_CSV_BYTES = 1024**3


def parse_price(raw: str) -> str | None:
    raw = raw.strip().replace("\u00a0", " ").replace("\u202f", " ").replace("\u2009", " ")
    if not _PRICE.fullmatch(raw):
        return None
    amount = Decimal(re.sub(r"\s*(?:€|EUR)$", "", raw, flags=re.I).replace(" ", "").replace(",", "."))
    return format(amount, ".2f") if amount > 0 else None


def read_archive(path: Path, day: date, chains: set[str]) -> Iterator[dict[str, str | None]]:
    """Read selected retailer rows from a local ZIP without extracting its members."""
    with zipfile.ZipFile(path) as archive:
        members = [
            (chain, entry)
            for entry in archive.infolist()
            if not entry.is_dir() and entry.filename.lower().endswith(".csv")
            and (chain := chain_for_file(entry.filename)) in chains
        ]
        if not members:
            raise ValueError("no matching retailer CSVs in this ZIP")
        if sum(entry.file_size for _, entry in members) > _MAX_TOTAL_CSV_BYTES:
            raise ValueError("selected CSVs exceed the 1 GiB uncompressed limit")
        for chain, entry in members:
            try:
                with archive.open(entry) as raw, io.TextIOWrapper(raw, encoding="utf-8-sig", newline="") as stream:
                    rows = csv.reader(stream, strict=True)
                    header = next(rows, [])
                    if tuple(col.strip().casefold() for col in header[:7]) != _EXPECTED_COLUMNS:
                        raise ValueError("unrecognized header or column order")
                    malformed = 0
                    while True:
                        try:
                            row = next(rows)
                        except StopIteration:
                            break
                        except csv.Error:
                            malformed += 1
                            continue
                        if len(row) < 7:
                            continue
                        ekatte, store, name, code, _, retail, promo = (cell.strip() for cell in row[:7])
                        name = clean_name(name)
                        price = parse_price(retail)
                        if price is None or not name:
                            continue
                        promo_price = parse_price(promo)
                        if promo_price is not None and Decimal(promo_price) >= Decimal(price):
                            promo_price = None
                        external_id, store_name, address = split_store(store)
                        yield {
                            "snapshot_date": day.isoformat(),
                            "chain": chain,
                            "product_code": code or name.lower(),
                            "name": name,
                            "price_eur": price,
                            "promo_price_eur": promo_price,
                            "store_external_id": external_id,
                            "store_name": store_name,
                            "store_address": address,
                            "ekatte": ekatte or None,
                        }
                    if malformed:
                        print(f"kzp-prices: {entry.filename!r}: skipped {malformed} malformed CSV row(s)", file=sys.stderr)
            except (ValueError, csv.Error, RuntimeError, zipfile.BadZipFile) as exc:
                raise ValueError(f"{entry.filename!r}: {exc}") from exc


_CSV_COLUMNS = (
    "snapshot_date",
    "chain",
    "product_code",
    "name",
    "price_eur",
    "promo_price_eur",
    "store_external_id",
    "store_name",
    "store_address",
    "ekatte",
)



def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Local KZP ZIP archive")
    parser.add_argument("--date", required=True, type=date.fromisoformat, help="Snapshot date (YYYY-MM-DD)")
    parser.add_argument("--chain", action="append", choices=sorted(CHAIN_FILE_PREFIXES), help="Retailer to include (repeatable)")
    parser.add_argument("--format", choices=("jsonl", "csv"), default="jsonl", help="Output format (default: jsonl)")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        records = read_archive(args.archive, args.date, set(args.chain or CHAIN_FILE_PREFIXES))
        if args.format == "csv":
            writer = csv.DictWriter(sys.stdout, fieldnames=_CSV_COLUMNS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(records)
        else:
            for record in records:
                print(json.dumps(record, ensure_ascii=False))
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        print(f"kzp-prices: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
