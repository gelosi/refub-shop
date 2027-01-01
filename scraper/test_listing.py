import unittest

from scraper import collect_listing_tiles, parse_specs, sync_playwright


class ListingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        cls.addClassCleanup(cls.playwright.stop)
        cls.browser = cls.playwright.chromium.launch()
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        self.page = self.browser.new_page()
        self.addCleanup(self.page.close)

    def test_empty_listing(self):
        self.page.set_content('<p>No refurbished products available.</p>')
        self.assertEqual(collect_listing_tiles(self.page), [])

    def test_single_page_without_next_button(self):
        self.page.set_content('''
            <div class="rf-refurb-producttile"><h3><a href="/a">Mac mini</a></h3></div>
            <div class="rf-refurb-producttile"><h3><a href="/b">Mac Studio</a></h3></div>
        ''')
        tiles = collect_listing_tiles(self.page)
        self.assertEqual([tile.select_one('a')['href'] for tile in tiles], ['/a', '/b'])

    def test_delayed_last_page(self):
        self.page.set_content('''
            <div class="rf-refurb-producttile"><h3><a href="/a">Mac mini</a></h3></div>
            <button data-analytics-pagination="next" onclick="
                this.setAttribute('aria-disabled', 'true')
                setTimeout(() => {
                    document.querySelector('a').href = '/b'
                    document.querySelector('a').textContent = 'Mac Studio'
                }, 200)">Next</button>
        ''')
        tiles = collect_listing_tiles(self.page)
        devices = [parse_specs(tile.get_text())[0]['device_type'] for tile in tiles]
        self.assertEqual(devices, ['Mac mini', 'Mac Studio'])

    def test_three_pages_with_native_disabled_button(self):
        self.page.set_content('''
            <div class="rf-refurb-producttile"><h3><a href="/1">Mac mini</a></h3></div>
            <button data-analytics-pagination="next" onclick="
                const link = document.querySelector('a')
                const number = Number(link.getAttribute('href').slice(1)) + 1
                link.href = '/' + number
                this.disabled = number === 3
            ">Next</button>
        ''')
        tiles = collect_listing_tiles(self.page)
        self.assertEqual([tile.select_one('a')['href'] for tile in tiles], ['/1', '/2', '/3'])

    def test_repeated_page_raises(self):
        self.page.set_content('''
            <div class="rf-refurb-producttile"><h3><a href="/a">Mac mini</a></h3></div>
            <button data-analytics-pagination="next" onclick="
                const link = document.querySelector('a')
                link.href = link.getAttribute('href') === '/a' ? '/b' : '/a'
            ">Next</button>
        ''')
        with self.assertRaisesRegex(RuntimeError, 'Repeated listing page starting with /a'):
            collect_listing_tiles(self.page)


if __name__ == '__main__':
    unittest.main()
