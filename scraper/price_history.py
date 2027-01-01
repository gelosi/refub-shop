"""Price history per country/SKU, and "price changed" notes derived from it.

File format, one line per item: "DE|abc12d/a": [[first_seen, last_seen, price], ...]
Prices are in the store's own currency, so exchange-rate moves are not changes.
A new entry is added only when the price changes.
"""
import json
import math
import os
from datetime import date, timedelta

if __package__:
    from .verify_data import product_identity
else:
    from verify_data import product_identity

HISTORY_FILE = "data/price_history.json"
KEEP_DAYS = 90
# (label, days back, how many days older than that the known price may be)
PERIODS = [("day", 1, 2), ("week", 7, 3), ("month", 30, 7)]


def item_key(product):
    return "|".join(product_identity(product))


def local_price(product):
    """Price in the store's currency, or None when missing or invalid."""
    price = product.get("original_price")
    if price is None:
        price = product.get("price")
    if isinstance(price, bool) or not isinstance(price, (int, float)):
        return None
    return price if math.isfinite(price) and price > 0 else None


def load_history(path=HISTORY_FILE):
    """Return {} when there is no file yet; raise ValueError when it is damaged."""
    try:
        with open(path, encoding="utf-8") as f:
            history = json.load(f)
    except FileNotFoundError:
        return {}
    try:
        for runs in history.values():
            if not runs:
                raise ValueError("item without prices")
            for first, last, price in runs:
                if date.fromisoformat(first) > date.fromisoformat(last) or not price > 0:
                    raise ValueError(f"bad entry {[first, last, price]}")
    except (AttributeError, TypeError, ValueError) as e:
        raise ValueError(f"Invalid price history in {path}: {e}") from e
    return history


def save_history(history, path=HISTORY_FILE):
    """Write to a temporary file first so an interrupted run cannot damage the history."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    lines = [f"{json.dumps(key)}:{json.dumps(history[key], separators=(',', ':'))}"
             for key in sorted(history)]
    temporary = f"{path}.tmp"
    with open(temporary, "w", encoding="utf-8") as f:
        f.write("{\n" + ",\n".join(lines) + "\n}\n")
    os.replace(temporary, path)


def update_history(history, products, today):
    """Record today's prices. Items that were not scraped are left as they are."""
    prices = {}
    for product in products:
        price = local_price(product)
        if price is not None:
            key = item_key(product)
            prices[key] = min(price, prices.get(key, price))
    if not prices:
        return

    day = today.isoformat()
    for key, price in prices.items():
        runs = history.setdefault(key, [])
        if runs and runs[-1][1] > day:
            continue
        if runs and runs[-1][2] == price:
            runs[-1][1] = day
        else:
            runs.append([day, day, price])

    oldest = (today - timedelta(days=KEEP_DAYS)).isoformat()
    for key in [k for k, runs in history.items() if runs[-1][1] < oldest]:
        del history[key]


def price_on(runs, target, max_age):
    """Last known (price, date) at `target`, or None if unknown or too old."""
    for first, last, price in reversed(runs):
        if first <= target.isoformat():
            seen = min(date.fromisoformat(last), target)
            return (price, seen.isoformat()) if (target - seen).days <= max_age else None
    return None


def price_notes(history, product, today):
    """Return [[period, old_price, date], ...] for the periods in which the price changed."""
    current = local_price(product)
    runs = history.get(item_key(product))
    if current is None or not runs:
        return []
    notes = []
    for label, days, max_age in PERIODS:
        known = price_on(runs, today - timedelta(days=days), max_age)
        # A longer period with the same old price would only repeat the note.
        if known and known[0] != current and all(known[0] != note[1] for note in notes):
            notes.append([label, *known])
    return notes


def apply_price_history(products, today, path=HISTORY_FILE):
    """Update the history file and attach notes. Never fails the scrape."""
    try:
        history = load_history(path)
        update_history(history, products, today)
        notes = [price_notes(history, product, today) for product in products]
        save_history(history, path)
    except Exception as e:
        print(f"WARNING: price history skipped, no price notes on this page: {e}")
        return
    for product, product_notes in zip(products, notes):
        product.pop("price_notes", None)
        if product_notes:
            product["price_notes"] = product_notes
    print(f"Price history: {len(history)} items tracked, {sum(map(bool, notes))} with price changes")
