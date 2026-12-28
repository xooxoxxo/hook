"""The guide, site/guide.html: its files, links and pictures, and the printed copy beside it."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
sys.path.insert(0, str(ROOT / "clients"))
from test_homepage import ELSEWHERE, Page, picture_size  # noqa: E402


class Guide(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (SITE / "guide.html").read_text("utf-8")
        cls.page = Page(cls.html)

    def test_every_local_file_exists(self):
        links = self.page.loads() + self.page.hrefs() + re.findall(r"url\((?!\")([^)#]+)\)", self.html)
        local = {u.partition("#")[0] for u in links if not ELSEWHERE.match(u)} - {"", "./"}
        self.assertIn("img/guide/cover.webp", local)
        self.assertEqual([u for u in sorted(local) if not (SITE / u).is_file()], [])

    def test_pictures_carry_their_real_size(self):
        pictures = [a for tag, a in self.page.tags if tag == "img" and a["src"].endswith(".webp")]
        self.assertGreaterEqual(len(pictures), 8)
        for a in pictures:
            with self.subTest(a["src"]):
                self.assertTrue(a["alt"])
                self.assertEqual((int(a["width"]), int(a["height"])), picture_size(SITE / a["src"]))

    def test_no_picture_is_left_over(self):
        for file in sorted((SITE / "img" / "guide").iterdir()):
            with self.subTest(file.name):
                self.assertIn(f"img/guide/{file.name}", self.html)

    def test_nothing_loads_from_elsewhere(self):
        self.assertEqual([u for u in self.page.loads() if ELSEWHERE.match(u) and not u.startswith("data:")], [])

    def test_sections_are_numbered_in_order(self):
        numbers = [int(n) for n in re.findall(r'class="sec-num">(\d\d)<', self.html)]
        self.assertEqual(numbers, list(range(1, len(numbers) + 1)))
        for wanted in re.findall(r"[Ss]ee section (\d\d)", self.html):
            self.assertIn(int(wanted), numbers)

    def test_the_pdf_has_a_page_for_every_sheet(self):
        pdf = (SITE / "guide.pdf").read_bytes()
        sheets = self.html.count('<section class="page')
        self.assertEqual(len(re.findall(rb"/Type\s*/Page\b(?!s)", pdf)), sheets)
        self.assertIn(f"in {sheets} printable pages", self.html)


if __name__ == "__main__":
    unittest.main()
