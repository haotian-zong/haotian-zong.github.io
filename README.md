# Haotian Zong · academic website

Open [the home page](docs/index.html) in a browser. All six pages work offline. External research, workshop, and profile links require internet access.

This is a static implementation of the approved al-folio layout with the Minimal Light color palette. The site uses system fonts and native HTML disclosures. All publishable files are in `docs/`. Relative paths support a domain root and a GitHub Pages project directory.

## Editing

- `content/profile.json` holds profile links and the order of featured papers.
- `content/papers.json` holds published works, venue information, author credits and sources.
- For a locally hosted paper, place the file in `docs/` and set its `pdf` filename in `content/papers.json`. The title and PDF link open that file by default. Set `linkTitleToPdf` to `false` to keep the title linked to the publication page. The Research page also generates PDF links for arXiv papers. The homepage omits the extra PDF links.
- `content/notes.json` holds published abstract paragraphs, short venue names, and dataset links. The abstract paragraphs support inline HTML for the papers’ original emphasis, links, and notes.
- `content/career.json` contains education, industry and research experience, presentations, teaching and service.
- `tools/build.py` contains the page templates, biography, and homepage news.
- `docs/style.css` and `docs/mark.svg` are the stylesheet and favicon. Rebuilding after a CSS edit updates the stylesheet URL so browsers load the new colors and styles.
- `docs/haotian-zong.jpg` is the optimized homepage portrait. Keep the original photo outside `docs/`.

From this directory, rebuild and check the site using Python 3. No packages are required.

```sh
python3 tools/build.py
python3 tools/check.py
```

## Local preview

```sh
python3 tools/preview.py
```

Keep the [local preview](http://127.0.0.1:8765/) open while editing. The tab refreshes automatically when a file in `docs/` changes, including after a rebuild. The server adds the refresh script to local responses only.
