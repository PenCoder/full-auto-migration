"""Generate the sample files for the test profiles (office profile and office.jpg).

The files are generated ONCE and committed. Profile builds copy the committed files and never
run this script. Running it again must give the same bytes; `--check` proves that.

    python testbench/fixtures/make_fixtures.py            # (re)write the fixtures
    python testbench/fixtures/make_fixtures.py --check    # regenerate into a temp folder, compare

Why the bytes are the same every time:
  - no random numbers, no dates, no file names from the OS: content depends only on the file index;
  - zip files (docx/xlsx/pptx) use a fixed timestamp, fixed entry order and no compression
    (a compressor may change its output between zlib versions, "stored" never does);
  - PDFs are written by hand, with exact byte offsets;
  - JPEGs use fixed Pillow parameters (see testbench/requirements.txt). A different Pillow or
    libjpeg version could produce other bytes, which is why the output is committed.

File counts follow baseline/test_profiles.md, profile 1 (office), without the 600 MB video.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
OFFICE_DIR = "office"          # files copied into the user's folders
WALLPAPER = "office.jpg"       # wallpaper, not copied into the user's folders
MANIFEST = "fixtures.sha256"

# --------------------------------------------------------------------------- zip (OOXML)

_ZIP_TIME = (1980, 1, 1, 0, 0, 0)   # earliest time a zip can store


def _zip(entries: list[tuple[str, str]]) -> bytes:
    """Build a zip from (name, text) pairs, in the given order, with fixed metadata."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as zf:
        for name, text in entries:
            info = zipfile.ZipInfo(name, date_time=_ZIP_TIME)
            info.compress_type = zipfile.ZIP_STORED
            info.create_system = 0          # Python writes 3 on Linux and 0 on Windows otherwise
            info.external_attr = 0
            zf.writestr(info, text.encode("utf-8"))
    return buf.getvalue()


_XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_PKG_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
_CT = "http://schemas.openxmlformats.org/package/2006/content-types"


def _rels(items: list[tuple[str, str, str]]) -> str:
    rows = "".join(f'<Relationship Id="{i}" Type="{_REL}/{t}" Target="{g}"/>' for i, t, g in items)
    return f'{_XML}<Relationships xmlns="{_PKG_REL}">{rows}</Relationships>'


def _content_types(overrides: list[tuple[str, str]]) -> str:
    rows = "".join(f'<Override PartName="{p}" ContentType="{c}"/>' for p, c in overrides)
    return (
        f'{_XML}<Types xmlns="{_CT}">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        f"{rows}</Types>"
    )


def make_docx(title: str, body: str) -> bytes:
    document = (
        f'{_XML}<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
        f"<w:p><w:r><w:t>{escape(title)}</w:t></w:r></w:p>"
        f"<w:p><w:r><w:t>{escape(body)}</w:t></w:r></w:p>"
        "</w:body></w:document>"
    )
    return _zip([
        ("[Content_Types].xml", _content_types([(
            "/word/document.xml",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml")])),
        ("_rels/.rels", _rels([("rId1", "officeDocument", "word/document.xml")])),
        ("word/document.xml", document),
    ])


def make_xlsx(title: str, rows: int) -> bytes:
    cells = []
    for r in range(1, rows + 1):
        text = title if r == 1 else f"row {r}"
        cells.append(
            f'<row r="{r}"><c r="A{r}" t="inlineStr"><is><t>{escape(text)}</t></is></c>'
            f'<c r="B{r}"><v>{r * 7}</v></c></row>'
        )
    sheet = (
        f'{_XML}<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<sheetData>{"".join(cells)}</sheetData></worksheet>'
    )
    workbook = (
        f'{_XML}<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        f'xmlns:r="{_REL}"><sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets></workbook>'
    )
    return _zip([
        ("[Content_Types].xml", _content_types([
            ("/xl/workbook.xml", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"),
            ("/xl/worksheets/sheet1.xml", "application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"),
        ])),
        ("_rels/.rels", _rels([("rId1", "officeDocument", "xl/workbook.xml")])),
        ("xl/workbook.xml", workbook),
        ("xl/_rels/workbook.xml.rels", _rels([("rId1", "worksheet", "worksheets/sheet1.xml")])),
        ("xl/worksheets/sheet1.xml", sheet),
    ])


_NS_P = "http://schemas.openxmlformats.org/presentationml/2006/main"
_NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
_EMPTY_TREE = (
    '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
    '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/>'
    '<a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
)


def _theme() -> str:
    """Smallest theme PowerPoint accepts: 12 colours, 3 font slots, 3 fills, 3 lines, 3 effects."""
    colours = "".join(
        f"<a:{n}><a:srgbClr val=\"{v}\"/></a:{n}>" for n, v in [
            ("dk2", "1F497D"), ("lt2", "EEECE1"), ("accent1", "4F81BD"), ("accent2", "C0504D"),
            ("accent3", "9BBB59"), ("accent4", "8064A2"), ("accent5", "4BACC6"),
            ("accent6", "F79646"), ("hlink", "0000FF"), ("folHlink", "800080")])
    fill = '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
    line = '<a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>'
    return (
        f'{_XML}<a:theme xmlns:a="{_NS_A}" name="Fixture"><a:themeElements>'
        '<a:clrScheme name="Fixture"><a:dk1><a:srgbClr val="000000"/></a:dk1>'
        f'<a:lt1><a:srgbClr val="FFFFFF"/></a:lt1>{colours}</a:clrScheme>'
        '<a:fontScheme name="Fixture"><a:majorFont><a:latin typeface="Calibri"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont>'
        '<a:minorFont><a:latin typeface="Calibri"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont></a:fontScheme>'
        f'<a:fmtScheme name="Fixture"><a:fillStyleLst>{fill}{fill}{fill}</a:fillStyleLst>'
        f"<a:lnStyleLst>{line}{line}{line}</a:lnStyleLst>"
        "<a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle>"
        "<a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst>"
        f"<a:bgFillStyleLst>{fill}{fill}{fill}</a:bgFillStyleLst></a:fmtScheme>"
        "</a:themeElements></a:theme>"
    )


def make_pptx(title: str) -> bytes:
    ns = f'xmlns:a="{_NS_A}" xmlns:r="{_REL}" xmlns:p="{_NS_P}"'
    ct = "application/vnd.openxmlformats-officedocument.presentationml"
    presentation = (
        f'{_XML}<p:presentation {ns}><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
        '<p:sldIdLst><p:sldId id="256" r:id="rId2"/></p:sldIdLst>'
        '<p:sldSz cx="9144000" cy="6858000"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>'
    )
    master = (
        f'{_XML}<p:sldMaster {ns}><p:cSld><p:spTree>{_EMPTY_TREE}</p:spTree></p:cSld>'
        '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" '
        'accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>'
        '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst></p:sldMaster>'
    )
    layout = (
        f'{_XML}<p:sldLayout {ns} type="blank"><p:cSld name="Blank"><p:spTree>{_EMPTY_TREE}</p:spTree></p:cSld>'
        "<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>"
    )
    slide = (
        f'{_XML}<p:sld {ns}><p:cSld><p:spTree>{_EMPTY_TREE}'
        '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Title"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
        '<p:spPr><a:xfrm><a:off x="685800" y="685800"/><a:ext cx="7772400" cy="1143000"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>'
        f"<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr lang=\"en-US\"/><a:t>{escape(title)}</a:t></a:r></a:p></p:txBody></p:sp>"
        "</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>"
    )
    return _zip([
        ("[Content_Types].xml", _content_types([
            ("/ppt/presentation.xml", f"{ct}.presentation.main+xml"),
            ("/ppt/slideMasters/slideMaster1.xml", f"{ct}.slideMaster+xml"),
            ("/ppt/slideLayouts/slideLayout1.xml", f"{ct}.slideLayout+xml"),
            ("/ppt/slides/slide1.xml", f"{ct}.slide+xml"),
            ("/ppt/theme/theme1.xml", "application/vnd.openxmlformats-officedocument.theme+xml"),
        ])),
        ("_rels/.rels", _rels([("rId1", "officeDocument", "ppt/presentation.xml")])),
        ("ppt/presentation.xml", presentation),
        ("ppt/_rels/presentation.xml.rels", _rels([
            ("rId1", "slideMaster", "slideMasters/slideMaster1.xml"), ("rId2", "slide", "slides/slide1.xml")])),
        ("ppt/slideMasters/slideMaster1.xml", master),
        ("ppt/slideMasters/_rels/slideMaster1.xml.rels", _rels([
            ("rId1", "slideLayout", "../slideLayouts/slideLayout1.xml"), ("rId2", "theme", "../theme/theme1.xml")])),
        ("ppt/slideLayouts/slideLayout1.xml", layout),
        ("ppt/slideLayouts/_rels/slideLayout1.xml.rels", _rels([("rId1", "slideMaster", "../slideMasters/slideMaster1.xml")])),
        ("ppt/slides/slide1.xml", slide),
        ("ppt/slides/_rels/slide1.xml.rels", _rels([("rId1", "slideLayout", "../slideLayouts/slideLayout1.xml")])),
        ("ppt/theme/theme1.xml", _theme()),
    ])


# --------------------------------------------------------------------------- PDF

def make_pdf(title: str, body: str) -> bytes:
    """One-page PDF 1.4 with built-in font Helvetica. Offsets in the xref table are computed."""
    def esc(s: str) -> str:
        return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    stream = f"BT /F1 18 Tf 72 720 Td ({esc(title)}) Tj 0 -28 Td /F1 12 Tf ({esc(body)}) Tj ET"
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
        "/Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for n, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{n} 0 obj\n{obj}\nendobj\n".encode("latin-1")
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii")
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode("ascii")
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode("ascii")
    return bytes(out)


# --------------------------------------------------------------------------- JPEG

def make_jpeg(size: tuple[int, int], seed: int, label: str) -> bytes:
    """Gradient picture with a label. The colours come from `seed`, so every picture differs."""
    w, h = size
    base = ((seed * 37) % 200 + 30, (seed * 91) % 200 + 30, (seed * 53) % 200 + 30)
    img = Image.new("RGB", size)
    draw = ImageDraw.Draw(img)
    for y in range(h):                       # vertical gradient, one line per row
        f = y / max(h - 1, 1)
        draw.line([(0, y), (w, y)], fill=tuple(int(c * (1 - 0.6 * f)) for c in base))
    draw.rectangle([w // 8, h // 4, w - w // 8, h - h // 4], outline=(255, 255, 255), width=max(w // 200, 2))
    draw.text((w // 8 + 10, h // 4 + 10), label, fill=(255, 255, 255))
    buf = io.BytesIO()
    # Fixed parameters; optimize and progressive off so the encoder has no data-dependent choices.
    img.save(buf, "JPEG", quality=85, subsampling=2, optimize=False, progressive=False)
    return buf.getvalue()


# --------------------------------------------------------------------------- the office profile

def office_files() -> dict[str, bytes]:
    """Relative path (forward slashes) -> bytes, for profile 1 without the 600 MB video."""
    files: dict[str, bytes] = {}
    work = "Documents/Work"
    for i in range(1, 21):
        files[f"{work}/report-{i:02d}.docx"] = make_docx(f"Report {i:02d}", f"Synthetic office document number {i}.")
    for i in range(1, 11):
        files[f"{work}/budget-{i:02d}.xlsx"] = make_xlsx(f"Budget {i:02d}", rows=5 + i)
    for i in range(1, 11):
        files[f"{work}/invoice-{i:02d}.pdf"] = make_pdf(f"Invoice {i:02d}", f"Synthetic invoice number {i}.")
    for i in range(1, 6):
        files[f"{work}/slides-{i:02d}.pptx"] = make_pptx(f"Presentation {i:02d}")
    for year in (2024, 2025, 2026):
        for i in range(1, 11):
            files[f"Documents/Archive/{year}/archive-{year}-{i:02d}.pdf"] = make_pdf(
                f"Archive {year} / {i:02d}", f"Synthetic archived document {i} from {year}.")
    for i in range(1, 11):
        files[f"Pictures/photo-{i:02d}.jpg"] = make_jpeg((1280, 720), seed=i, label=f"photo-{i:02d}")
    files["Desktop/notes.docx"] = make_docx("Desktop notes", "Synthetic note on the desktop.")
    files["Desktop/flyer.pdf"] = make_pdf("Flyer", "Synthetic flyer on the desktop.")
    files["Desktop/todo.txt"] = b"Synthetic to-do list.\r\n1. First item\r\n2. Second item\r\n"
    return files


def all_fixtures() -> dict[str, bytes]:
    """Every committed fixture file, keyed by path relative to testbench/fixtures/."""
    out = {f"{OFFICE_DIR}/{rel}": data for rel, data in office_files().items()}
    out[WALLPAPER] = make_jpeg((1920, 1080), seed=99, label="office wallpaper")
    return out


def manifest_text(files: dict[str, bytes]) -> str:
    """sha256sum-style list, sorted by path, LF line ends."""
    lines = [f"{hashlib.sha256(files[p]).hexdigest()}  {p}" for p in sorted(files)]
    return "\n".join(lines) + "\n"


def write_all(root: Path) -> dict[str, bytes]:
    files = all_fixtures()
    for rel, data in files.items():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    (root / MANIFEST).write_bytes(manifest_text(files).encode("ascii"))
    return files


def check() -> int:
    """Regenerate into a temp folder and compare with the committed files byte by byte."""
    with tempfile.TemporaryDirectory() as tmp:
        fresh = write_all(Path(tmp))
        problems = []
        for rel, data in sorted(fresh.items()):
            committed = HERE / rel
            if not committed.is_file():
                problems.append(f"missing: {rel}")
            elif committed.read_bytes() != data:
                problems.append(f"different: {rel}")
        committed_files = {
            p.relative_to(HERE).as_posix() for p in (HERE / OFFICE_DIR).rglob("*") if p.is_file()
        }
        for rel in sorted(committed_files - {k for k in fresh if k.startswith(OFFICE_DIR + "/")}):
            problems.append(f"unexpected: {rel}")
        if (HERE / MANIFEST).read_bytes() != manifest_text(fresh).encode("ascii"):
            problems.append(f"different: {MANIFEST}")
    for p in problems:
        print(p)
    print("fixtures are reproducible" if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="compare a fresh run with the committed files")
    args = parser.parse_args()
    if args.check:
        return check()
    files = write_all(HERE)
    print(f"wrote {len(files)} files to {HERE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
