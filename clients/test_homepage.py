"""The homepage (site/index.html): every file, link and picture on it exists, pictures carry
their real size and a description, nothing loads from another site, the page stays light, and
the pictures its scripts name exist, too. Standard library only."""
from __future__ import annotations

import importlib.util
import re
import struct
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
PAGE = SITE / "index.html"
FIRST_LIMIT = 700_000            # what a visitor loads before scrolling
WEIGHT_LIMIT = 3_000_000         # the page with every scene
SCRIPTS = ("valley.js", "lake.js", "moments.js", "site.js")
PICTURES = ("img/app", "img/lake")
spec = importlib.util.spec_from_file_location("build_docs_site", ROOT / "scripts" / "build-docs-site.py")
docs_site = importlib.util.module_from_spec(spec)
spec.loader.exec_module(docs_site)

ELSEWHERE = re.compile(r"^(?:[a-zA-Z][a-zA-Z0-9+.-]*:|//)")
CSS_URL = re.compile(r"""url\(\s*['"]?([^'")]+)""")
CSS_IMPORT = re.compile(r"""@import\s+(?:url\(\s*)?['"]?([^'")\s;]+)""")


def picture_size(path: Path) -> tuple[int, int]:
    """Width and height from the header of a PNG, a lossless WebP or an AVIF."""
    data = path.read_bytes()
    if data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR":
        return struct.unpack(">II", data[16:24])
    if data[:4] == b"RIFF" and data[8:16] == b"WEBPVP8L":
        bits = int.from_bytes(data[21:25], "little")
        return (bits & 0x3FFF) + 1, (bits >> 14 & 0x3FFF) + 1
    if data[4:12] == b"ftypavif":
        at = data.index(b"ispe") + 8                 # after the name, version and flags
        return struct.unpack(">II", data[at:at + 8])
    raise ValueError(f"{path.name}: not a PNG, a lossless WebP or an AVIF")


class Page(HTMLParser):
    """The tags in order, the CSS, and the text inside every element that has an id."""

    VOID = {"img", "meta", "link", "br", "wbr", "source", "input", "hr", "embed"}

    def __init__(self, text: str):
        super().__init__()
        self.tags: list[tuple[str, dict[str, str]]] = []
        self.css = ""
        self.text: dict[str, str] = {}
        self._open: list[tuple[str, str]] = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        self.tags.append((tag, a))
        self.css += a.get("style", "") + "\n"
        if tag not in self.VOID:
            self._open.append((tag, a.get("id", "")))

    def handle_endtag(self, tag):
        if tag in self.VOID:                         # "<br/>" reports an end tag too
            return
        while self._open and self._open.pop()[0] != tag:
            pass

    def handle_data(self, data):
        if self._open and self._open[-1][0] == "style":
            self.css += data
        for _, name in self._open:
            if name:
                self.text[name] = self.text.get(name, "") + data

    def every(self, *names: str) -> list[dict[str, str]]:
        return [a for tag, a in self.tags if tag in names]

    def hrefs(self) -> list[str]:
        return [a["href"] for a in self.every("a") if "href" in a]

    def loads(self) -> list[str]:
        """What the browser fetches to show the page, as written."""
        found = [a["href"] for a in self.every("link") if "href" in a and a.get("rel") != "canonical"]
        for a in self.every("img", "script", "source", "iframe", "video", "audio", "embed", "object"):
            found += [a[name] for name in ("src", "poster", "data") if name in a]
            found += [part.split()[0] for part in a.get("srcset", "").split(",") if part.strip()]
        return found + CSS_URL.findall(self.css) + CSS_IMPORT.findall(self.css)


class Homepage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = PAGE.read_text("utf-8")
        cls.page = Page(cls.html)

    def test_every_local_file_exists(self):
        links = self.page.loads() + self.page.hrefs()
        local = {u.partition("#")[0] for u in links if not ELSEWHERE.match(u)} - {""}
        self.assertTrue(local)
        outside = [u for u in sorted(local) if SITE.resolve() not in (SITE / u).resolve().parents]
        self.assertEqual(outside, [])
        missing = [u for u in sorted(local) if not u.startswith("docs/") and not (SITE / u).is_file()]
        self.assertEqual(missing, [])

    def test_links_into_the_docs_resolve(self):
        links = [u[len("docs/"):] for u in self.page.hrefs() if u.startswith("docs/")]
        self.assertTrue(links)
        with tempfile.TemporaryDirectory() as tmp:
            pages = {p.name: p.read_text("utf-8") for p in docs_site.build(Path(tmp))}
        broken = []
        for link in links:
            name, _, anchor = link.partition("#")
            page = pages.get(name or "index.html")
            if page is None or (anchor and f'id="{anchor}"' not in page):
                broken.append(link)
        self.assertEqual(broken, [])

    def test_links_inside_the_page_resolve(self):
        ids = [a["id"] for _, a in self.page.tags if "id" in a]
        self.assertEqual(sorted(ids), sorted(set(ids)))
        self.assertEqual([u for u in self.page.hrefs() if u.startswith("#") and u[1:] not in ids], [])

    def test_pictures_carry_their_real_size(self):
        for img in self.page.every("img"):
            with self.subTest(img["src"]):
                width, height = picture_size(SITE / img["src"])
                given = int(img.get("width", 0)), int(img.get("height", 0))
                if img["src"].startswith("img/brand/"):      # the logo is shown smaller than it is
                    self.assertGreater(given[0], 0)
                    self.assertEqual(given[0] * height, given[1] * width)
                else:
                    self.assertEqual(given, (width, height))

    def test_pictures_have_a_description(self):
        for img in self.page.every("img"):
            with self.subTest(img["src"]):
                self.assertIn("alt", img)
                name = img["src"].rpartition("/")[2]
                if img["src"].startswith("img/app/") and not name.startswith("world-"):
                    self.assertTrue(img["alt"].strip())

    def test_nothing_loads_from_another_site(self):
        away = [u for u in self.page.loads() if ELSEWHERE.match(u) and not u.startswith("data:")]   # data: is in the page
        self.assertEqual(away, [])

    def scripts(self) -> str:
        return "".join((SITE / name).read_text("utf-8") for name in SCRIPTS)

    def test_the_page_stays_light(self):
        files = {PAGE} | {SITE / u for u in self.page.loads() if not ELSEWHERE.match(u)}
        files |= {f for folder in PICTURES for f in (SITE / folder).iterdir()}
        self.assertLess(sum(f.stat().st_size for f in files), WEIGHT_LIMIT)

    def test_the_first_screen_stays_light(self):
        names = re.search(r"const names = \[(.*?)\]", (SITE / "valley.js").read_text("utf-8")).group(1)
        scene = [next((SITE / "img/lake").glob(f"{n}.*")) for n in re.findall(r"'(\w+)'", names)]
        self.assertGreater(len(scene), 3)
        early = [SITE / a["src"] for a in self.page.every("img") if a.get("loading") != "lazy" and "still" not in a.get("class", "")]
        fonts = [SITE / u for u in self.page.loads() if u.endswith(".woff2")]
        files = {PAGE, *(SITE / name for name in SCRIPTS), *scene, *early, *fonts}
        self.assertLess(sum(f.stat().st_size for f in files), FIRST_LIMIT)

    def test_the_pictures_the_scripts_name_exist(self):
        files = {f.name for f in (SITE / "img/lake").iterdir()}
        named = re.findall(r"'([\w*-]+\.(?:avif|webp))'", (SITE / "lake.js").read_text("utf-8"))
        self.assertGreater(len(named), 10)
        lost = [n for n in named if not any(re.fullmatch(re.escape(n).replace(r"\*", r"\w+"), f) for f in files)]
        self.assertEqual(lost, [])
        plain = [a["data-plain"] for a in self.page.every("img") if "data-plain" in a]
        self.assertEqual([p for p in plain if not (SITE / "img/app" / f"{p}.webp").is_file()], [])

    def test_no_picture_is_left_over(self):
        text = self.html + self.scripts() + (ROOT / "scripts" / "docs-site" / "docs.css").read_text("utf-8")
        for folder in PICTURES:
            for file in sorted((SITE / folder).iterdir()):
                stem = file.stem
                forms = {file.name, f"data-plain=\"{stem}\"", re.sub(r"\d$", "${n}", stem), re.sub(r"^(day|sunset|night|dawn)-man$", "${name}-man", stem),
                         re.sub(r"-(west|east|pond)$", "-*", stem) + file.suffix, f"'{stem}'"}
                with self.subTest(file.name):
                    self.assertTrue(any(form in text for form in forms))

    def test_headings_step_down_one_level_at_a_time(self):
        levels = [int(tag[1]) for tag, _ in self.page.tags if re.fullmatch(r"h[1-6]", tag)]
        self.assertEqual(levels.count(1), 1)
        self.assertEqual(levels[0], 1)
        self.assertEqual([(a, b) for a, b in zip(levels, levels[1:]) if b > a + 1], [])

    def test_the_install_line_is_the_documented_one(self):
        install = (ROOT / "docs" / "install.md").read_text("utf-8")
        documented = next(line for line in install.splitlines() if line.startswith("curl ") and "get.sh" in line)
        self.assertEqual(self.page.text.get("cmd", "").strip(), documented.strip())

    def test_the_version_is_stamped(self):
        # The deploy stamps the page, so no real version is compared: a release PR would fail on the old one.
        spots = self.html.count("data-hook-version")
        self.assertGreater(spots, 0)
        self.assertEqual(docs_site.stamp(self.html, "9.8.7").count("9.8.7"), spots)


if __name__ == "__main__":
    unittest.main()
