"""Acquire selected public figure files. A decoded image still needs visual review."""
import argparse
import hashlib
import io
import ipaddress
import json
from pathlib import Path
import re
import socket
import time
from collections import Counter
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.parse import unquote, urlsplit
from urllib.request import HTTPRedirectHandler, build_opener, getproxies, proxy_bypass

from PIL import Image


# Only static publisher assets. Reject arbitrary redirects and non-image routes.
HOSTS = {
    "ars.els-cdn.com": r"/content/image/",
    "media.springernature.com": r"/(?:full|[lmw]+\d+|original)/springer-static/image/",
    "static-content.springer-cdn.net": r"/(?:image|esm)/",
    "www.nature.com": r"/(?:articles/[^/]+/figures/|[a-z0-9-]+/journal/.+/images/)",
    "cdn.ncbi.nlm.nih.gov": r"/pmc/blobs/",
    "pmc-oa-opendata.s3.amazonaws.com": r"/PMC\d+(?:\.\d+)?/",
}
FORMATS = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}
MAX_BYTES = 12 * 1024 * 1024
MAX_AREA = 24_000_000
DENIAL = {401, 403, 407, 429, 451}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def check_url(url):
    if not isinstance(url, str) or len(url) > 2048 or not url.isascii():
        raise ValueError("invalid URL")
    u = urlsplit(url)
    path = unquote(u.path)
    if (u.scheme != "https" or u.netloc not in HOSTS or u.query or u.fragment
            or not re.fullmatch(r"[A-Za-z0-9_./:()~+,-]+", path)
            or ".." in path or not re.match(HOSTS[u.netloc], path)
            or not re.search(r"\.(?:png|webp|jpe?g)$", path, re.I)
            or any(ord(c) <= 32 for c in url)):
        raise ValueError("not an allowed publisher image URL")
    # An HTTPS proxy resolves the allowlisted host remotely.
    if not getproxies().get("https") or proxy_bypass(u.netloc):
        for addr in socket.getaddrinfo(u.netloc, 443, type=socket.SOCK_STREAM):
            if not ipaddress.ip_address(addr[4][0]).is_global:
                raise ValueError("non-public address")


def download(url, timeout):
    check_url(url)
    deadline = time.monotonic() + timeout
    with build_opener(NoRedirect()).open(url, timeout=timeout) as response:
        mime = response.headers.get_content_type()
        if mime not in ("image/jpeg", "image/png", "image/webp", "application/octet-stream", "binary/octet-stream"):
            raise ValueError(f"unexpected content type {mime}")
        if int(response.headers.get("Content-Length", "0")) > MAX_BYTES:
            raise ValueError("file too large")
        data = bytearray()
        while time.monotonic() < deadline:
            chunk = response.read1(65536)
            if not chunk:
                return bytes(data)
            data.extend(chunk)
            if len(data) > MAX_BYTES:
                raise ValueError("file too large")
        raise TimeoutError("stream deadline exceeded")


def verify(data, local):
    if len(data) > MAX_BYTES:
        raise ValueError("file too large")
    with Image.open(io.BytesIO(data), formats=list(FORMATS)) as im:
        if im.width * im.height > MAX_AREA or max(im.size) > 16384:
            raise ValueError("pixel limit exceeded")
        if not local and (min(im.size) < 100 or max(im.size) < 300):
            raise ValueError("thumbnail too small")
        im.load()
        return im.width, im.height, FORMATS[im.format]


def acquire(candidates, out, per_role=2, attempts=5, timeout=8, offline=False, local=(), tried=(), roles=None):
    """Return an auditable manifest. Never open local paths supplied by a candidate."""
    folder = Path(out) / "images"
    folder.mkdir(parents=True, exist_ok=True)
    files = {f"local-{i}": (role, path) for i, (role, path) in enumerate(local, 1)}
    queue = [({"id": key, "role": role, "source": "user", "filename": path.name}, path)
             for key, (role, path) in files.items()]
    queue.extend((row, None) for row in candidates)
    used, counts, seen, cached, records = Counter(), Counter(), {}, {}, []
    for n, (candidate, src) in enumerate(queue, 1):
        role = str(candidate.get("role") or "general")
        row = dict(candidate, id=candidate.get("id") or f"candidate-{n}",
                   role=role, attempts=[], status="failed")
        for field in ("path", "resolved_url", "sha256"):
            row.pop(field, None)
        records.append(row)
        if not src:
            if any(row.get(k) in tried for k in ("img", "hd") if isinstance(row.get(k), str)):
                row.update(status="skipped", reason="previous round")
                continue
            if offline:
                row["status"] = "offline"
                continue
            if counts[role] >= per_role or used[role] >= attempts:
                row.update(status="skipped", reason="quota" if counts[role] >= per_role else "budget")
                continue
            used[role] += 1
        urls = [src.name] if src else list(dict.fromkeys(
            candidate[k] for k in ("img", "hd") if isinstance(candidate.get(k), str) and candidate[k]))
        if not urls:
            row["reason"] = "no image URL"
        for url in urls:
            entry = {"url": url}
            row["attempts"].append(entry)
            try:
                if not src and url in cached:
                    prior, stop = cached[url]
                    entry.update(prior, cached=True)
                    if entry["status"] == "failed":
                        if stop:
                            break
                        continue
                else:
                    if src:
                        if not src.is_file():
                            raise ValueError("local file missing")
                        with src.open("rb") as f:
                            data = f.read(MAX_BYTES + 1)
                    else:
                        data = download(url, timeout)
                    width, height, ext = verify(data, bool(src))
                    digest = hashlib.sha256(data).hexdigest()
                    path = folder / f"{digest}.{ext}"
                    if not path.exists():
                        path.write_bytes(data)
                    elif hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                        raise ValueError("cached bytes differ")
                    entry.update(status="local" if src else "downloaded", sha256=digest,
                                 width=width, height=height, path="images/" + path.name)
                    if not src:
                        cached[url] = (entry, False)
            except (OSError, ValueError, HTTPException, Image.DecompressionBombError,
                    SyntaxError, OverflowError) as exc:
                stop = False
                reason = str(exc) if isinstance(exc, ValueError) else type(exc).__name__
                if isinstance(exc, HTTPError):
                    exc.close()
                    reason = f"HTTP {exc.code}"
                    stop = exc.code in DENIAL or 300 <= exc.code < 400
                entry.update(status="failed", reason=reason)
                if not src:
                    cached[url] = (entry, stop)
                if stop:
                    break
                continue
            key = (role, entry["sha256"])
            if key in seen:
                row.update(status="duplicate", duplicate_of=seen[key])
                break
            seen[key] = row["id"]
            for field in ("status", "width", "height", "sha256", "path"):
                row[field] = entry[field]
            if not src:
                row["resolved_url"] = url
                counts[role] += 1
            break
    report = {"items": records, "offline": offline, "counts": dict(Counter(r["status"] for r in records))}
    if roles:
        report["roles"] = roles
    (folder.parent / "review.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8")
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidates", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--per-role", type=int, default=2, help="remote successes per role")
    p.add_argument("--attempts", type=int, default=5, help="maximum candidate rows per role")
    p.add_argument("--timeout", type=float, default=8, help="seconds per image request")
    p.add_argument("--offline", action="store_true")
    p.add_argument("--after", type=Path, action="append", default=[],
                   help="skip attempted images from a previous review.json, repeat as needed")
    p.add_argument("--local", action="append", default=[], metavar="ROLE=FILE",
                   help="also verify and copy this local image, repeat as needed")
    a = p.parse_args()
    if not (1 <= a.per_role <= 20 and 1 <= a.attempts <= 50 and 0 < a.timeout <= 60):
        p.error("per-role 1..20, attempts 1..50, timeout (0,60]")
    files = []
    for arg in a.local:
        role, _, filename = arg.partition("=")
        if not role or not filename:
            p.error("expected --local ROLE=FILE")
        files.append((role, Path(filename)))
    data = json.loads(a.candidates.read_text(encoding="utf-8-sig"))
    rows = data.get("items") if isinstance(data, dict) else data
    if not isinstance(rows, list) or not all(isinstance(x, dict) for x in rows):
        p.error("expected a list or an object containing an items list")
    tried = set()
    try:
        for prior in a.after:
            if prior.resolve() == (a.out / "review.json").resolve():
                p.error("use a different output directory for each review round")
            for row in json.loads(prior.read_text(encoding="utf-8-sig"))["items"]:
                if row.get("attempts"):
                    tried.update(row[k] for k in ("img", "hd") if isinstance(row.get(k), str))
    except (OSError, ValueError, AttributeError, KeyError, TypeError):
        p.error("expected a previous review.json")
    result = acquire(rows, a.out, a.per_role, a.attempts, a.timeout, a.offline, files, tried,
                     data.get("roles") if isinstance(data, dict) else None)
    print(a.out / "review.json", result["counts"])


if __name__ == "__main__":
    main()
