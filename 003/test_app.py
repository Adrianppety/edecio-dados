import unittest

from app import build_catalog_page, build_grouped_chart, search_clothes


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.items = [
            {
                "id": 1,
                "name": "Camiseta preta",
                "category": "Camisetas",
                "gender": "Unissex",
                "size": "M",
                "color": "Preto",
                "price": 50,
                "stock": 3,
                "photo_url": "https://example.com/image.jpg",
            },
            {
                "id": 2,
                "name": "Camiseta branca",
                "category": "Camisetas",
                "gender": "Feminino",
                "size": "P",
                "color": "Branco",
                "price": 40,
                "stock": 2,
                "photo_url": "https://example.com/white.jpg",
            },
        ]

    def test_search_combines_exact_filters_and_maximum_price(self):
        results = search_clothes(
            self.items,
            {"category": "camisetas", "color": "preto"},
            max_price=60,
        )
        self.assertEqual([1], [item["id"] for item in results])

    def test_grouped_chart_contains_category_and_group_labels(self):
        chart = build_grouped_chart(self.items)
        self.assertIn("Camisetas", chart)
        self.assertIn("Unissex", chart)
        self.assertIn("Feminino", chart)
        self.assertIn("<svg", chart)

    def test_catalog_escapes_user_supplied_html(self):
        item = dict(self.items[0], name="<script>alert(1)</script>")
        page = build_catalog_page([item])
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertIn("&lt;script&gt;", page)


if __name__ == "__main__":
    unittest.main()
