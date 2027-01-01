# Apple Refurbished Store Tracker

Track Apple Refurbished deals across multiple countries and browse them in one simple HTML page.

### [https://gelosi.github.io/refub-shop](https://gelosi.github.io/refub-shop)

The scraper collects refurbished Apple products from supported country stores, converts prices to EUR for easier comparison, and generates a standalone `index.html` dashboard with filters and sorting.

## What It Covers

The scraper currently supports these stores:

- Germany (`DE`)
- Ireland (`IE`)
- Netherlands (`NL`)
- France (`FR`)
- Poland (`PL`)
- Austria (`AT`)
- Spain (`ES`)
- Switzerland (`CH`)
- Italy (`IT`)
- Belgium (`BE`)
- United Kingdom (`UK`)

## What You Get

- A single generated `index.html` file
- Browsing by country, category, device, RAM, and storage
- Prices normalized to EUR
- Direct links to the Apple product pages

## Running It

Run everything:

```bash
./run_scraper.sh
```

Run only specific countries:

```bash
./run_scraper.sh --countries UK CH BE IE
```

Run the verifier only:

```bash
python3 scraper/verify_data.py
```

Run the local pagination regression tests (using the environment and Chromium installed by `run_scraper.sh`):

```bash
.venv/bin/python3 -m unittest discover -s scraper -p 'test_*.py' -v
```

These tests use local HTML fixtures to check listing pagination, including delayed page updates and repeated pages. The data verifier checks RAM and storage completeness in the generated output; it cannot detect products omitted during collection.

## Where To Look Next

- Human-facing output: [index.html](index.html)
- Main scraper: [scraper.py](scraper/scraper.py)
- Verifier: [verify_data.py](scraper/verify_data.py)
- More technical project guidance: [AGENTS.md](AGENTS.md)

If you just want the results, use the GitHub Pages link above or open the generated `index.html`.
