"""PDF export (via LibreOffice) and page previews for visual review.

Previews are contact sheets (several pages per image) so the whole document can be checked with a
few image reads; single pages are kept too for a closer look.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from . import config as C

SHEET_COLS, SHEET_ROWS = 4, 2


class RenderError(Exception):
    pass


def to_pdf(cfg: C.Config, docx_files: list[Path], pdf_dir: Path) -> list[Path]:
    soffice = C.find_soffice()
    if not soffice:
        raise RenderError("LibreOffice not found (TECHDOCS_SOFFICE or ~/.local/opt/libreoffice); "
                          "the .docx is built but has no PDF/preview")
    py = C.find_lo_python(soffice)
    if not py:
        raise RenderError(f"no bundled python next to {soffice}; cannot drive UNO")
    pdf_dir.mkdir(parents=True, exist_ok=True)
    profile = cfg.path_of("build") / "lo_profile"
    profile.mkdir(parents=True, exist_ok=True)
    script = Path(__file__).with_name("uno_export.py")
    r = subprocess.run([py, str(script), soffice, str(profile), str(pdf_dir), *map(str, docx_files)],
                       capture_output=True, text=True, timeout=600 + 120 * len(docx_files))
    done, failed = [], []
    for line in r.stdout.splitlines():
        if line.startswith("OK "):
            done.append(Path(line[3:].strip()))
        elif line.startswith("FAIL"):
            failed.append(line)
    if failed or r.returncode not in (0, 1):
        raise RenderError("; ".join(failed) or r.stderr[-400:])
    return done


def previews(cfg: C.Config, pdf: Path, dpi: int = 110) -> list[Path]:
    """Page PNGs (110 DPI: figure and table text legible) + contact sheets (8 pages, half size) under
    <build>/preview/<stem>/. Returns the sheets; open page-NN.png for a close look."""
    if not shutil.which("pdftoppm"):
        raise RenderError("pdftoppm (poppler-utils) not found")
    out = cfg.path_of("build") / "preview" / pdf.stem
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    subprocess.run(["pdftoppm", "-r", str(dpi), "-png", str(pdf), str(out / "page")], check=True, timeout=300)
    pages = sorted(out.glob("page-*.png"))
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return pages
    sheets, per = [], SHEET_COLS * SHEET_ROWS
    for s in range(0, len(pages), per):
        imgs = [Image.open(p).convert("RGB") for p in pages[s:s + per]]
        imgs = [im.resize((im.width * 6 // 11, im.height * 6 // 11)) for im in imgs]
        w, h = imgs[0].size
        sheet = Image.new("RGB", (SHEET_COLS * (w + 10) + 10, SHEET_ROWS * (h + 30) + 10), "#888888")
        draw = ImageDraw.Draw(sheet)
        for i, im in enumerate(imgs):
            x, y = 10 + (i % SHEET_COLS) * (w + 10), 10 + (i // SHEET_COLS) * (h + 30)
            sheet.paste(im, (x, y + 20))
            draw.text((x, y + 2), f"p{s + i + 1}", fill="white")
        path = out / f"sheet-{s // per + 1:02d}.png"
        sheet.save(path)
        sheets.append(path)
    return sheets
