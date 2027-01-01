import contextlib
from datetime import date, timedelta
import io
from pathlib import Path
import tempfile
import unittest

from price_history import (
    apply_price_history, load_history, price_notes, save_history, update_history,
)

TODAY = date(2027, 1, 31)


def item(price, country="DE", sku="abc12d", **extra):
    return {"country": country, "price": price,
            "url": f"https://www.apple.com/shop/product/{sku}/a/x?fnode=1", **extra}


def ago(days):
    return TODAY - timedelta(days=days)


def history_of(*observations):
    history = {}
    for days, product in observations:
        update_history(history, [product], ago(days))
    return history


class PriceHistoryTest(unittest.TestCase):
    def notes(self, *observations):
        history = history_of(*observations)
        return [(n[0], n[1]) for n in price_notes(history, observations[-1][1], TODAY)]

    def test_each_period_is_compared_with_its_own_price(self):
        self.assertEqual(
            self.notes((30, item(900)), (7, item(800)), (1, item(700)), (0, item(600))),
            [("day", 700), ("week", 800), ("month", 900)])

    def test_repeated_old_price_is_reported_once_for_the_shortest_period(self):
        self.assertEqual(self.notes((30, item(900)), (1, item(900)), (0, item(800))),
                         [("day", 900)])

    def test_unchanged_and_new_items_have_no_notes(self):
        self.assertEqual(self.notes((30, item(900)), (1, item(900)), (0, item(900))), [])
        self.assertEqual(self.notes((0, item(900))), [])

    def test_short_gap_is_bridged_but_a_stale_price_is_not(self):
        self.assertEqual(self.notes((3, item(900)), (0, item(800))), [("day", 900)])
        self.assertEqual(self.notes((4, item(900)), (0, item(800))), [])
        self.assertEqual(self.notes((60, item(900)), (0, item(800))), [])

    def test_note_has_the_date_the_old_price_was_last_seen(self):
        history = history_of((3, item(900)), (0, item(800)))
        self.assertEqual(price_notes(history, item(800), TODAY),
                         [["day", 900, ago(3).isoformat()]])

    def test_exchange_rate_moves_are_ignored(self):
        self.assertEqual(self.notes((1, item(230, original_price=1000)),
                                    (0, item(240, original_price=1000))), [])

    def test_missing_prices_and_empty_runs_leave_history_unchanged(self):
        history = history_of((1, item(900)))
        before = repr(history)
        for products in ([], [item(0)], [item(None)], [item(float("nan"))]):
            update_history(history, products, TODAY)
            self.assertEqual(repr(history), before)
        self.assertEqual(price_notes(history, item(0), TODAY), [])

    def test_partial_country_run_keeps_other_countries(self):
        history = history_of((1, item(900, "DE")), (0, item(950, "FR")))
        self.assertEqual(len(history), 2)
        self.assertEqual(history["DE|abc12d/a"], [[ago(1).isoformat()] * 2 + [900]])

    def test_same_day_reruns_use_the_latest_price(self):
        history = history_of((1, item(900)), (1, item(850)), (1, item(850)), (0, item(800)))
        self.assertEqual(price_notes(history, item(800), TODAY)[0][1], 850)

    def test_items_unseen_for_long_are_removed(self):
        self.assertEqual(list(history_of((91, item(1, sku="old")), (90, item(1, sku="kept")),
                                         (0, item(1, sku="new")))),
                         ["DE|kept/a", "DE|new/a"])

    def test_file_round_trip_and_first_run(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "data" / "history.json")
            self.assertEqual(load_history(path), {})
            history = history_of((1, item(900)), (0, item(800)))
            save_history(history, path)
            self.assertEqual(load_history(path), history)

    def test_damaged_file_is_kept_and_does_not_stop_the_scrape(self):
        damaged = ["{broken", "[]", "null", '{"a": []}', '{"a": [["x", "y", 1]]}',
                   '{"a": [["2027-01-01", "2027-01-02", "1"]]}', '{"a": 5}']
        for content in damaged:
            with self.subTest(content=content), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "history.json"
                path.write_text(content)
                products = [item(900)]
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    apply_price_history(products, TODAY, str(path))
                self.assertIn("WARNING", output.getvalue())
                self.assertEqual(path.read_text(), content)
                self.assertNotIn("price_notes", products[0])


if __name__ == "__main__":
    unittest.main()
