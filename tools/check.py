"""Check the generated local site without making network requests."""

from collections import Counter
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
import json

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids = set()
        self.links = []
        self.tags = Counter()
        self.text = []
        self.name_parts = []
        self.name_tag = None
        self.path = path
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        self.tags[tag] += 1
        home_heading = tag == "h1" and self.path.name == "index.html"
        wordmark = tag == "a" and "wordmark" in attr.get("class", "").split()
        if home_heading or wordmark:
            self.name_tag = tag
        if "id" in attr:
            assert attr["id"] not in self.ids, (self.path, attr["id"])
            self.ids.add(attr["id"])
        for key in ("href", "src"):
            if key in attr:
                self.links.append(attr[key])

    def handle_endtag(self, tag):
        if tag == self.name_tag:
            self.name_tag = None

    def handle_data(self, text):
        self.text.append(text)
        if self.name_tag:
            self.name_parts.append(text)


def normalized(text):
    return " ".join(text.split())


def main():
    pages = {p.name: Page(p) for p in DOCS.glob("*.html")}
    profile = json.loads((ROOT / "content/profile.json").read_text(encoding="utf-8"))
    email = profile["email"]
    email_prefix = email.partition("@")[0] + "@"
    papers = json.loads((ROOT / "content/papers.json").read_text(encoding="utf-8"))
    stylesheet_version = sha256((DOCS / "style.css").read_bytes()).hexdigest()[:12]
    assert set(pages) == {"index.html", "research.html", "experience.html", "talks.html", "teaching.html", "service.html"}
    paper_pdfs = {p["pdf"] for p in papers if p.get("pdf")}
    assert {f.relative_to(DOCS).as_posix() for f in DOCS.rglob("*.[pP][dD][fF]")} == paper_pdfs
    for pdf in paper_pdfs:
        assert pdf in pages["research.html"].links
        with (DOCS / pdf).open("rb") as source:
            assert source.read(5) == b"%PDF-", pdf
    assert pages["research.html"].tags["article"] == len(papers)
    assert all(p["group"] == "publications" and p["url"] for p in papers)
    assert len({p["id"] for p in papers}) == len(papers)
    research = normalized("".join(pages["research.html"].text))
    for p in papers:
        assert p["id"] in pages["research.html"].ids
        assert normalized(p["title"]) in research, p["title"]
        if p["id"] != "society":
            assert all("technical report" not in venue.lower() for venue in p["venues"]), p["title"]
    count = 0
    for name, page in pages.items():
        assert f"style.css?v={stylesheet_version}" in page.links, f"Rebuild {name} after editing the stylesheet"
        assert set(pages).issubset(page.links), f"Missing navigation link on {name}"
        assert page.tags["h1"] == 1
        assert page.tags["main"] == 1
        assert normalized("".join(page.name_parts)) == profile["name"], f"Check the displayed name on {name}"
        text = normalized("".join(page.text))
        assert all(s not in text.lower() for s in ("under review", "in preparation", "curriculum vitae"))
        assert all(s not in text for s in ("GPA", "555-555", "Lorem ipsum"))
        contact_links = {url for url in page.links if url.startswith("mailto:" + email_prefix)}
        assert contact_links == {f"mailto:{email}"}, f"Check the contact link on {name}"
        assert email_prefix.casefold() not in text.casefold(), f"Contact address displayed on {name}"
        for href in page.links:
            u = urlsplit(href)
            assert href and u.scheme in ("", "https", "mailto"), (name, href)
            if u.scheme:
                continue
            dest = u.path or name
            assert "/" not in dest and (DOCS / dest).is_file(), (name, href)
            if u.fragment:
                assert u.fragment in pages[dest].ids, (name, href)
            count += 1
    print(f"Verified {len(pages)} pages, {len(papers)} research records and {count} local links and assets.")


if __name__ == "__main__":
    main()
