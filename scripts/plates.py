"""Make local contact sheets for visual inspection. Requires Pillow.

Input: {"items": [{"id": "x", "role": "layout", "path": "x.png", ...}]}.
Paths in the manifest are relative to its directory. No URLs are fetched.
The optional anchor is a local image, resolved from the working directory.
"""
import argparse
import hashlib
import json
import math
import struct
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont, ImageOps
except ImportError:
    raise SystemExit("Contact sheets require Pillow. Install it with python -m pip install Pillow")

WIDTH, HEIGHT, PER_PAGE = 480, 367, 6


def read_image(path):
    if not path.is_file():
        raise FileNotFoundError("File missing or not a regular file")
    if path.stat().st_size > 32 * 1024**2:
        raise ValueError("File exceeds 32 MiB")
    with Image.open(path, formats=("PNG", "JPEG", "WEBP", "GIF")) as im:
        if im.width * im.height > 24_000_000 or max(im.size) > 32000:
            raise ValueError("Image exceeds 24 MP or 32000 px on one side")
        if getattr(im, "is_animated", False):
            raise ValueError("Provide one still frame")
        im = ImageOps.exif_transpose(im)
        if "A" in im.getbands() or "transparency" in im.info:
            rgba = im.convert("RGBA")
            im = Image.new("RGB", rgba.size, "white")
            im.paste(rgba, mask=rgba.getchannel("A"))
        return im.convert("RGB")


def describe(im):
    """Measure page-level marks and non-paper colors on a white matte."""
    tile = im.resize((96, 96), Image.Resampling.BOX)
    bins = [0] * 64
    ink = Image.new("L", tile.size)
    marks = []
    for r, g, b in struct.iter_unpack("BBB", tile.tobytes()):
        # Ignore small compression variations on a white page.
        level = max(0, 245 - min(r, g, b))
        marks.append(level)
        bins[(r // 64) * 16 + (g // 64) * 4 + b // 64] += level
    ink.putdata(marks)
    grid = list(ink.resize((8, 8), Image.Resampling.BOX).tobytes())
    total = max(1, sum(bins))
    return dict(size=list(im.size), aspect=round(im.width / im.height, 6),
                ink_8x8=grid, rgb_4x4x4=[round(v / total, 6) for v in bins])


def similarity(a, b):
    """An exploratory cue only. No claim of scientific or stylistic fit."""
    def overlap(key):
        x, y = a[key], b[key]
        mass = max(sum(x), sum(y))
        return sum(map(min, x, y)) / mass if mass else 1.0
    layout = overlap("ink_8x8")
    palette = overlap("rgb_4x4x4")
    ratio = a["aspect"] / b["aspect"]
    aspect = min(ratio, 1 / ratio)
    return dict(layout=round(layout, 4), palette=round(palette, 4),
                aspect=round(aspect, 4),
                heuristic=round(.55 * layout + .30 * palette + .15 * aspect, 4))


def font():
    for name in ("msyh.ttc", "DejaVuSans.ttf", "Arial.ttf"):
        try:
            return ImageFont.truetype(name, 19)
        except OSError:
            pass
    return ImageFont.load_default()


def sheet(rows, output):
    cols = min(3, len(rows))
    page = Image.new("RGB", (WIDTH * cols, HEIGHT * math.ceil(len(rows) / cols)), "white")
    pen = ImageDraw.Draw(page)
    face = font()
    for i, (row, thumbnail) in enumerate(rows):
        x, y = i % cols * WIDTH, i // cols * HEIGHT
        pen.rectangle((x, y, x+WIDTH-1, y+HEIGHT-1), outline="#cdd9df")
        label = row["code"] + "   " + row["role_label"][:80]
        while pen.textlength(label, font=face) > WIDTH - 34:
            label = label[:-4] + "..."
        pen.text((x+16, y+9), label, font=face, fill="#183b50")
        page.paste(thumbnail, (x+(WIDTH-thumbnail.width)//2,
                              y+36+(HEIGHT-36-thumbnail.height)//2))
    page.save(output)
    print(output)


def build(manifest, out, anchor=None):
    src = json.loads(manifest.read_text(encoding="utf-8-sig"))
    if not isinstance(src, dict) or not isinstance(src.get("items"), list):
        raise ValueError("Expected an object with an items array")
    items = src["items"]
    if not all(isinstance(r, dict) and "id" in r and isinstance(r.get("role"), str)
               for r in items):
        raise ValueError("Each item requires id and role")
    ref = describe(read_image(anchor)) if anchor else None
    out.mkdir(parents=True, exist_ok=True)
    report = out / "plates.json"
    files = [report] + [out / f"plate-{i+1:02d}.png"
                        for i in range(math.ceil(len(items)/PER_PAGE))]
    sources = [manifest] + ([anchor] if anchor else [])
    sources += [manifest.parent / r["path"] for r in items if local_path(r.get("path"))]
    if any(p.is_symlink() for p in files) or set(map(Path.resolve, files)) & set(map(Path.resolve, sources)):
        raise ValueError("Use a separate output directory to avoid overwriting a source")
    seen, roles, pages, thumbs = {}, {}, [], []
    for row in items:
        role = " ".join(row["role"].split())
        role_label = roles.setdefault(role, role if role.isascii() and role else f"role-{len(roles)+1:02d}")
        row.update(role_label=role_label, code=None, sheet=None, plate_status="missing")
        if not row.get("path"):
            row["plate_error"] = "No local path supplied"
            continue
        try:
            if not local_path(row["path"]):
                raise ValueError("Only local image paths are allowed")
            im = read_image(manifest.parent / row["path"])
        except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as err:
            row.update(plate_status="missing" if isinstance(err, FileNotFoundError) else "failed",
                       plate_error=str(err))
            continue
        digest = hashlib.sha256(str(im.size).encode())
        digest.update(im.tobytes())
        key = row["pixel_sha256"] = digest.hexdigest()
        if key in seen:
            first = seen[key]
            row.update(plate_status="duplicate", code=first["code"], sheet=first["sheet"],
                       visual=first["visual"])
            continue
        details = describe(im)
        if ref:
            details["similarity"] = similarity(details, ref)
        filename = files[1 + len(seen) // PER_PAGE]
        row.update(plate_status="ready", code=f"R{len(seen)+1:03d}",
                   sheet=filename.name, visual=details)
        seen[key] = row
        im.thumbnail((WIDTH-24, HEIGHT-56), Image.Resampling.LANCZOS)
        thumbs.append((row, im))
        if len(thumbs) == PER_PAGE:
            sheet(thumbs, filename)
            pages.append(filename.name)
            thumbs.clear()
    if thumbs:
        sheet(thumbs, filename)
        pages.append(filename.name)
    src.update(sheets=pages, unique_images=len(seen), anchor_path=str(anchor) if anchor else None,
               plate_note="Codes identify unique displayed RGB pixels on white. The optional heuristic "
                          "compares ink layout (55%), palette (30%) and aspect (15%). "
                          "Inspect the original figures before selecting references.")
    report.write_text(json.dumps(src, ensure_ascii=False, indent=2), encoding="utf-8")
    print(report)
    return len(seen)


def local_path(value):
    return (isinstance(value, str) and bool(value) and "\x00" not in value
            and not value.replace("\\", "/").startswith("//") and "://" not in value
            and ":" not in value[2:])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--anchor", help="Local image used for visual comparison")
    args = parser.parse_args()
    if args.anchor is not None and not local_path(args.anchor):
        parser.error("Use a local anchor path")
    try:
        return 0 if build(args.manifest, args.out, Path(args.anchor) if args.anchor else None) else 1
    except (OSError, ValueError, Image.DecompressionBombError) as err:
        parser.error(str(err))


if __name__ == "__main__":
    raise SystemExit(main())
