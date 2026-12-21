"""Serve the built academic site locally and refresh open previews after edits."""

from functools import partial
from hashlib import sha256
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
from urllib.parse import urlsplit


DOCS = Path(__file__).resolve().parents[1] / "docs"
REVISION_PATH = "/__preview_revision"
RELOAD_SCRIPT = """<script>
(() => {
  async function checkForChanges() {
    try {
      const response = await fetch("__REVISION_PATH__", {cache: "no-store"});
      if (response.ok && (await response.text()) !== "__LOADED_REVISION__") {
        location.reload();
        return;
      }
    } catch {
      // The local server may be restarting.
    }
    setTimeout(checkForChanges, 1500);
  }
  setTimeout(checkForChanges, 1500);
})();
</script>
""".replace("__REVISION_PATH__", REVISION_PATH).encode("utf-8")


def site_revision(directory):
    """Track saves, additions and deletions without reading the paper PDFs each time."""
    revision = sha256()
    for path in sorted(Path(directory).rglob("*")):
        try:
            stat = path.stat()
        except FileNotFoundError:
            continue  # An editor can replace files while the directory is being scanned.
        revision.update(f"{path.relative_to(directory)}:{stat.st_mtime_ns}:{stat.st_size}\n".encode())
    return revision.hexdigest()[:16].encode("ascii")


class PreviewHandler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def response_body(self, content_type, data):
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        return BytesIO(data)

    def send_head(self):
        url_path = urlsplit(self.path).path
        if url_path == REVISION_PATH:
            return self.response_body("text/plain", site_revision(self.directory))

        path = Path(self.translate_path(self.path))
        if url_path.endswith("/"):
            path = path / "index.html"
        if path.suffix == ".html" and path.is_file():
            script = RELOAD_SCRIPT.replace(b"__LOADED_REVISION__", site_revision(self.directory))
            page = path.read_bytes().replace(b"</body>", script + b"</body>", 1)
            return self.response_body("text/html; charset=utf-8", page)

        # A browser switching from the old server can still send its cached timestamp.
        del self.headers["If-Modified-Since"]
        return super().send_head()

    def log_request(self, code="-", size="-"):
        if urlsplit(self.path).path != REVISION_PATH:
            super().log_request(code, size)


if __name__ == "__main__":
    handler = partial(PreviewHandler, directory=DOCS)
    with ThreadingHTTPServer(("127.0.0.1", 8765), handler) as server:
        print("Local preview with automatic refresh: http://127.0.0.1:8765/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
