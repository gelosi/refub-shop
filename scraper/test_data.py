import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import mock_open, patch

from bs4 import BeautifulSoup

from scraper import (
    deduplicate_products,
    extract_listing_image,
    extract_listing_images,
    generate_html,
)
from verify_data import collect_metrics, main


def product(**updates):
    record = {
        "country": "DE", "category": "mac", "name": "MacBook Air",
        "url": "https://www.apple.com/de/shop/product/abc12d/a/macbook?fnode=mac",
        "image": "https://store.storeimages.cdn-apple.com/mac.jpg",
        "price": 999.0,
        "specs": {"device_type": "MacBook Air", "ram": 16, "ssd": 256,
                  "screen": 13.6, "chip": "M4"},
    }
    record.update(updates)
    return record


class ListingDataTest(unittest.TestCase):
    def test_lazy_images_are_matched_by_sku_without_image_dom(self):
        data = {"tiles": [
            {"productDetailsUrl": "/de/shop/product/abc12d/a/old-slug?fnode=mac",
             "image": {"sources": [
                 {"type": "image/webp", "srcSet": "https://images.test/mac.webp"},
                 {"type": "image/jpeg", "srcSet": "https://images.test/mac.jpg 2x"},
             ]}},
            {"productDetailsUrl": "/de/shop/product/xyz34d/a/display",
             "image": {"sources": [
                 {"type": "image/webp", "srcSet": "https://images.test/display.webp"},
             ]}},
        ]}
        soup = BeautifulSoup(
            '<script>window.REFURB_GRID_BOOTSTRAP = ' + json.dumps(data)
            + '; window.other = true;</script>', "html.parser",
        )
        images = extract_listing_images(soup)
        for sku, expected in [("ABC12D", "https://images.test/mac.jpg"),
                              ("xyz34d", "https://images.test/display.webp")]:
            with self.subTest(sku=sku):
                tile = BeautifulSoup(
                    f'<li><div class="rf-refurb-producttile-tilehero"></div>'
                    f'<h3><a href="/de/shop/product/{sku}/a/new-slug?fnode=other">'
                    'Product</a></h3></li>', "html.parser",
                )
                self.assertEqual(extract_listing_image(tile, images), expected)

    def test_rendered_image_is_kept_when_metadata_has_no_match(self):
        tile = BeautifulSoup(
            '<li><h3><a href="/de/shop/product/unknown/a/mac">Mac</a></h3>'
            '<img data-srcset="https://images.test/one.jpg 1x, '
            'https://images.test/two.jpg 2x"></li>', "html.parser",
        )
        self.assertEqual(extract_listing_image(tile, {"abc/a": "wrong.jpg"}),
                         "https://images.test/one.jpg")

    def test_absent_and_malformed_image_metadata(self):
        self.assertEqual(extract_listing_images(BeautifulSoup("", "html.parser")), {})
        self.assertEqual(extract_listing_images(BeautifulSoup(
            '<script>window.REFURB_GRID_BOOTSTRAP = {"tiles": null};</script>',
            "html.parser",
        )), {})
        with self.assertRaises(ValueError):
            extract_listing_images(BeautifulSoup(
                '<script>window.REFURB_GRID_BOOTSTRAP = broken;</script>', "html.parser",
            ))

    def test_category_overlap_merges_gaps_but_retains_countries_and_variants(self):
        first = product(image="", specs={"ram": None, "ssd": 256, "device_type": "Mac"})
        duplicate = product(url="/de/shop/product/ABC12D/A/other-slug?fnode=accessories")
        other_country = product(country="FR")
        other_variant = product(url="/de/shop/product/abc13d/a/macbook")
        unique = deduplicate_products([first, duplicate, other_country, other_variant])
        self.assertEqual(len(unique), 3)
        self.assertEqual(unique[0]["image"], duplicate["image"])
        self.assertEqual(unique[0]["specs"]["ram"], 16)
        self.assertEqual(unique[0]["specs"]["device_type"], "MacBook Air")
        self.assertEqual(first["image"], "")
        self.assertEqual(first["specs"]["ram"], None)
        self.assertEqual(collect_metrics(unique)["duplicate_products"], 0)

    def test_issue_box_reports_images_and_duplicates_separately(self):
        output = mock_open()
        with patch("scraper.open", output):
            generate_html([product(image=""), product()])
        html = output().write.call_args.args[0]
        self.assertIn("Issues: Missing image URLs: 1 · Duplicate products: 1", html)
        self.assertNotIn("Mac missing RAM", html)


class VerificationTest(unittest.TestCase):
    def run_verifier(self, products):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "index.html"
            path.write_text("const products = " + json.dumps(products) + ";")
            with patch("sys.argv", ["verify_data.py", "--index", str(path)]):
                with contextlib.redirect_stdout(io.StringIO()):
                    return main()

    def test_valid_output_passes(self):
        self.assertEqual(self.run_verifier([product()]), 0)

    def test_verifier_fails_on_data_regressions(self):
        cases = {
            "no products": [],
            "missing image": [product(image="")],
            "null image": [product(image=None)],
            "duplicate SKU": [product(), product(url="/de/shop/product/ABC12D/A/other")],
            "invalid price": [product(price=0)],
            "nonfinite price": [product(price=float("nan"))],
            "missing RAM": [product(specs={"ram": None, "ssd": 256})],
            "missing SSD": [product(specs={"ram": 16, "ssd": None})],
            "implausible RAM": [product(specs={"ram": 1024, "ssd": 256})],
        }
        for label, products in cases.items():
            with self.subTest(label=label):
                self.assertEqual(self.run_verifier(products), 1)
