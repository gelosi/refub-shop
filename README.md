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
- "Overview" landing view: the cheapest iPhone, iPad, Watch, MacBook, MacBook Pro, iMac, Mac mini, Mac Studio and external display across all countries
- "Best prices" view (`#best`): the country where each device is cheapest
- "Country review" view (`#countries`): the cheapest offer per device in each country, grouped by category
- Price-change notes since yesterday, last week and last month, in the store's own currency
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

Run the local regression tests (using the environment and Chromium installed by `run_scraper.sh`):

```bash
.venv/bin/python3 -m unittest discover -s scraper -p 'test_*.py' -v
```

These tests cover listing pagination, images for tiles that have not scrolled into view, category overlap, and verifier failures. The data verifier checks RAM and storage completeness, missing image URLs, duplicate country/SKU listings, and invalid prices. It exits with a nonzero status when these checks fail or the dataset is empty. It cannot detect products omitted during collection; the scraper separately compares collected tiles with Apple's advertised listings.

## Price History

Each scrape records prices in `data/price_history.json`, one line per country and SKU: `[first seen, last seen, price]`, with a new entry only when the price changes. Items not seen for 90 days are removed.

An item gets a note only when an old enough, recent enough price is known, so missing days or countries simply mean no note. If the file is damaged, the scraper prints a warning, builds the page without notes and leaves the file alone. Restore it from git, or rebuild it from past versions of `index.html` (needs full git history):

```bash
python3 scripts/seed_price_history.py
```

## Where To Look Next

- Human-facing output: [index.html](index.html)
- Main scraper: [scraper.py](scraper/scraper.py)
- Price history: [price_history.py](scraper/price_history.py)
- Verifier: [verify_data.py](scraper/verify_data.py)
- More technical project guidance: [AGENTS.md](AGENTS.md)

If you just want the results, use the GitHub Pages link above or open the generated `index.html`.
