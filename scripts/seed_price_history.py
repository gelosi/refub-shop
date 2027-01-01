"""One-off: rebuild data/price_history.json from the index.html versions in git."""
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scraper"))
from price_history import HISTORY_FILE, save_history, update_history
from verify_data import PRODUCTS_PATTERN


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True).stdout.decode("utf-8")


def products_in(commit):
    match = PRODUCTS_PATTERN.search(git("show", f"{commit}:index.html"))
    return json.loads(match.group(1)) if match else []


def main():
    # --full-history: without it git hides daily commits that came in through merges.
    log = git("log", "--full-history", "--no-merges", "--format=%ct %H", "--", "index.html")
    commits = sorted((int(time), commit) for time, commit in map(str.split, log.splitlines()))
    history = {}
    with ThreadPoolExecutor(4) as pool:
        for (time, _), products in zip(commits, pool.map(products_in, [c for _, c in commits])):
            update_history(history, products, datetime.fromtimestamp(time, timezone.utc).date())
    save_history(history)
    print(f"Seeded {len(history)} items from {len(commits)} versions into {HISTORY_FILE}")


if __name__ == "__main__":
    main()
