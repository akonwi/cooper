"""Check dope's static export using only Python's standard library."""
from html.parser import HTMLParser
from pathlib import Path
import unittest
from urllib.parse import unquote, urljoin, urlsplit

WEBSITE = Path(__file__).resolve().parents[1]
PUBLIC = WEBSITE / "public"
DIST = WEBSITE / "dist"
MICA = "https://cdn.jsdelivr.net/npm/@akonwi/mica@0.14.0/"
GITHUB = "https://github.com/akonwi/cooper"
REPO = WEBSITE.parent
DOCS = {
    "docs/": "README.md",
    "docs/getting-started/": "getting-started.md",
    "docs/building-interfaces/": "building-interfaces.md",
    "docs/declarative/": "declarative.md",
    "docs/keymaps/": "keymaps.md",
    "docs/api-reference/": "api-reference.md",
}


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.elements = []
        self.navs = {}
        self.nav = None
        self.text = {"h1": ""}
        self.ard_blocks = []
        self.capture = None
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.elements.append((tag, attrs))
        if tag == "nav":
            self.nav = attrs.get("id", attrs.get("class"))
            self.navs[self.nav] = []
        elif self.nav is not None:
            self.navs[self.nav].append((tag, attrs))
        if tag == "code" and attrs.get("class") == "language-ard":
            self.ard_blocks.append("")
            self.capture = "code"
        elif tag in self.text:
            self.capture = tag

    def handle_endtag(self, tag):
        if tag == "nav":
            self.nav = None
        if tag == self.capture:
            self.capture = None

    def handle_data(self, data):
        if self.capture == "code":
            self.ard_blocks[-1] += data
        elif self.capture:
            self.text[self.capture] += data

    @property
    def ids(self):
        return [a["id"] for _, a in self.elements if "id" in a]

    @property
    def links(self):
        return [a["href"] for t, a in self.elements if t == "a" and "href" in a]


class SiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (DIST / "index.html").is_file():
            raise AssertionError("Run `dope export` from website/ first")
        cls.pages = {f: Page(f) for f in DIST.rglob("*.html")}
        cls.landing = cls.pages[DIST / "index.html"]

    def test_static_pages_and_styles(self):
        self.assertEqual(set(self.pages), {DIST / route / "index.html" for route in ("", *DOCS)})
        for path, page in self.pages.items():
            with self.subTest(path=path.relative_to(DIST)):
                tags = [tag for tag, _ in page.elements]
                self.assertEqual(tags.count("h1"), 1)
                self.assertEqual(tags.count("main"), 1)
                self.assertEqual([a for t, a in page.elements if t == "script"],
                                 [{"type": "module", "src": MICA + "header.js"}])
                self.assertIn("m-header", tags)
                self.assertTrue(any(t == "nav" and a.get("id") == "site-nav" and "popover" not in a
                                    for t, a in page.elements))
                self.assertTrue(any(t == "button" and "data-menu" in a and a.get("popovertarget") == "site-nav"
                                    for t, a in page.elements))
                self.assertIn(("html", {"lang": "en"}), page.elements)
                self.assertIn("main", page.ids)
                self.assertEqual(len(page.ids), len(set(page.ids)))
                styles = [a["href"] for t, a in page.elements
                          if t == "link" and a.get("rel") == "stylesheet"]
                depth = len(path.parent.relative_to(DIST).parts)
                self.assertEqual(styles, [MICA + "mica.css", ("../" * depth or "./") + "style.css"])

    def test_local_targets_at_root_and_repository_path(self):
        for base in ("/", "/cooper/"):
            for source, page in self.pages.items():
                route = source.relative_to(DIST).as_posix().removesuffix("index.html")
                for tag, attrs in page.elements:
                    if tag == "img":
                        self.assertTrue(attrs.get("alt"))
                    for key in ("href", "src", "srcset"):
                        if key not in attrs:
                            continue
                        values = [attrs[key]] if key != "srcset" else [
                            part.strip().split()[0] for part in attrs[key].split(",")
                        ]
                        for value in values:
                            with self.subTest(base=base, source=route, target=value):
                                url = urlsplit(urljoin(f"https://example.test{base}{route}", value))
                                self.assertEqual(url.scheme, "https")
                                if url.netloc != "example.test":
                                    repo_path = url.path.split("/", 5)
                                    if (url.netloc == "github.com" and len(repo_path) == 6
                                            and repo_path[1:3] == ["akonwi", "cooper"]
                                            and repo_path[4] == "main"):
                                        path = REPO / unquote(repo_path[5])
                                        self.assertTrue(path.resolve().is_relative_to(REPO))
                                        if repo_path[3] == "blob":
                                            self.assertTrue(path.is_file(), str(path))
                                        elif repo_path[3] == "tree":
                                            self.assertTrue(path.is_dir(), str(path))
                                    continue
                                self.assertTrue(url.path.startswith(base), "URL escapes the site mount")
                                target = DIST / unquote(url.path[len(base):])
                                if url.path.endswith("/"):
                                    target /= "index.html"
                                self.assertTrue(target.resolve().is_relative_to(DIST))
                                self.assertTrue(target.is_file(), str(target))
                                if url.fragment:
                                    self.assertIn(unquote(url.fragment), self.pages[target].ids)

    def test_docs_render_existing_guides_and_rewrite_links(self):
        self.assertIn("./docs/", self.landing.links)
        self.assertIn("./docs/getting-started/", self.landing.links)
        for route, filename in DOCS.items():
            page = self.pages[DIST / route / "index.html"]
            first_line = (REPO / "docs" / filename).read_text(encoding="utf-8").splitlines()[0]
            self.assertEqual(page.text["h1"], first_line.removeprefix("# "))
            self.assertIn(("article", {"id": "main", "class": "doc", "tabindex": "-1"}), page.elements)
            self.assertIn(("a", {"class": "skip-link", "href": "#main"}), page.elements)
            if filename != "README.md":
                self.assertIn(("code", {"class": "language-ard"}), page.elements)
        overview = (DIST / "docs/index.html").read_text(encoding="utf-8")
        # Check links in the rendered Markdown itself, not just the sidebar.
        article = overview.split("<article", 1)[1].split("</article>", 1)[0]
        for route in DOCS:
            if route not in ("docs/", "docs/api-reference/"):
                self.assertIn(f'href="../{route}"', article)
        for package in ("cooper", "cooperui", "coopercui", "cooperkeymap"):
            self.assertIn(f'href="../docs/api-reference/#{package}"', article)
        for prefix in ("/tree/main/docs/adrs", "/blob/main/benchmarks/", "/blob/main/docs/development.md"):
            self.assertNotIn(GITHUB + prefix, article)
        keymaps = self.pages[DIST / "docs/keymaps/index.html"]
        self.assertIn("#register-a-scope", keymaps.links)

    def test_guide_navigation_marks_the_same_page_in_the_rail_and_mobile_menu(self):
        self.assertFalse(any("data-compact" in a for _, a in self.landing.navs["site-nav"]))
        for route in DOCS:
            with self.subTest(route=route):
                page = self.pages[DIST / route / "index.html"]
                self.assertTrue(any("data-compact" in a for _, a in page.navs["site-nav"]))
                root = "../" * route.count("/")
                expected = [root + target for target in DOCS]
                for nav in ("site-nav", "docs-links docs-guides"):
                    links = [a for t, a in page.navs[nav] if t == "a" and a["href"] in expected
                             and a.get("aria-current") != "true"]
                    self.assertEqual([a["href"] for a in links], expected)
                    self.assertEqual([a["href"] for a in links if a.get("aria-current") == "page"],
                                     [root + route])

    def test_section_navigation_matches_the_article_in_both_layouts(self):
        for route in DOCS:
            with self.subTest(route=route):
                page = self.pages[DIST / route / "index.html"]
                self.assertIn(("details", {"class": "docs-contents"}), page.elements)
                expected = ["#" + a["id"] for t, a in page.elements if t == "h2"]
                for nav in ("docs-links docs-sections", "docs-links docs-sections docs-outline"):
                    self.assertEqual([a["href"] for t, a in page.navs[nav] if t == "a"], expected)

    def test_docs_do_not_require_a_repository_checkout(self):
        for route in DOCS:
            with self.subTest(route=route):
                path = DIST / route / "index.html"
                for prefix in ("/blob/main/", "/tree/main/"):
                    self.assertFalse(any(link.startswith(GITHUB + prefix) and link != GITHUB + "/blob/main/LICENSE"
                                         for link in self.pages[path].links))
                article = path.read_text(encoding="utf-8").split("<article", 1)[1].split("</article>", 1)[0]
                self.assertNotIn("python3 test_", article)
                self.assertNotIn("cd examples", article)

    def test_copyable_programs_match_tested_apps(self):
        examples = {
            "getting-started": "first_app.ard",
            "building-interfaces": "fixtures/docs_layout.ard",
            "declarative": "fixtures/docs_cui.ard",
            "keymaps": "fixtures/docs_keymap.ard",
        }
        for route, filename in examples.items():
            with self.subTest(route=route):
                page = self.pages[DIST / f"docs/{route}/index.html"]
                source = (REPO / "examples" / filename).read_text(encoding="utf-8")
                self.assertEqual(page.ard_blocks[0], source.removesuffix("\n"))

    def test_copyable_lifecycle_program_matches_tested_app(self):
        guide = self.pages[DIST / "docs/declarative/index.html"]
        source = (REPO / "examples/fixtures/docs_cui_lifecycle.ard").read_text(encoding="utf-8")
        self.assertIn(source.removesuffix("\n"), guide.ard_blocks)

    def test_static_highlighting_and_greeting_screenshot(self):
        for file, page in self.pages.items():
            with self.subTest(page=file.relative_to(DIST)):
                highlights = [a for t, a in page.elements if t == "pre" and "shiki" in a.get("class", "").split()]
                self.assertEqual(len(highlights), len(page.ard_blocks))
                for block in highlights:
                    self.assertIn("mica", block.get("class", "").split())
                    self.assertIn("background-color:var(--color-surface-raised)", block.get("style", ""))
        quickstart = self.pages[DIST / "docs/getting-started/index.html"]
        self.assertIn(("code", {"class": "language-sh"}), quickstart.elements)
        self.assertTrue(any(t == "img" and a.get("src") == "../../first-app.png"
                            and "Hello, Ada!" in a.get("alt", "") for t, a in quickstart.elements))

    def test_example_and_recording_match_sources(self):
        self.assertEqual(self.landing.ard_blocks[0],
                         (WEBSITE / "snippets/hello.ard").read_text(encoding="utf-8").strip())
        self.assertEqual((DIST / "dashboard.gif").read_bytes(),
                         (REPO / "screenshots/dashboard.gif").read_bytes())
        for asset in PUBLIC.iterdir():
            with self.subTest(asset=asset.name):
                self.assertEqual((DIST / asset.name).read_bytes(), asset.read_bytes())
        self.assertIn(("source", {"media": "(prefers-reduced-motion: reduce)",
                                  "srcset": "dashboard.png"}), self.landing.elements)


if __name__ == "__main__":
    unittest.main()
