
from dataclasses import dataclass, field
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, BadZipFile

import re
import pymupdf

from docx import Document
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn


MAX_BYTES = 10 * 1024 * 1024
MAX_PAGES = 20

BULLET = re.compile(
    r"^\s*(?:[•●▪◦‣·–—*-]|\d+[.)])\s+"
)


@dataclass
class Resume:

    name: str
    kind: str

    lines: list[str] = field(default_factory=list)

    bullet_lines: set[int] = field(
        default_factory=set
    )

    pages: int | None = None
    empty_pages: int = 0
    images: int = 0
    tables: int | None = 0
    columns: bool = False
    small_font_ratio: float | None = None
    text_boxes: int | None = None
    header_text: str = ""
    footer_text: str = ""

    warnings: list[str] = field(
        default_factory=list
    )

    @property
    def text(self):

        return "\n".join(self.lines)


def add_line(doc, text, bullet=False):

    for line in text.splitlines():

        line = line.strip()

        if line:

            if bullet or BULLET.match(line):

                doc.bullet_lines.add(
                    len(doc.lines)
                )

            doc.lines.append(line)


def possible_columns(rects, width):

    rects = [
        r for r in rects
        if r[2] - r[0] >= width * 0.14
    ]

    for fraction in (0.3, 0.4, 0.5, 0.6, 0.7):

        split = width * fraction

        left = [
            r for r in rects
            if r[2] < split - 5
        ]

        right = [
            r for r in rects
            if r[0] > split + 5
        ]

        if len(left) >= 3 and len(right) >= 3:

            overlap = min(
                max(r[3] for r in left),
                max(r[3] for r in right)
            ) - max(
                min(r[1] for r in left),
                min(r[1] for r in right)
            )

            if overlap > 60:

                return True

    return False


def parse_pdf(name, data):

    out = Resume(name, "PDF")

    total = 0
    tiny = 0
    table_unknown = False

    with pymupdf.open(
        stream=data,
        filetype="pdf"
    ) as pdf:

        if pdf.needs_pass:

            raise ValueError(
                "Password-protected PDFs are not supported."
            )

        if len(pdf) > MAX_PAGES:

            raise ValueError(
                f"Upload a PDF of {MAX_PAGES} pages or fewer."
            )

        out.pages = len(pdf)

        for page in pdf:

            if not page.get_text().strip():

                out.empty_pages += 1

            page_data = page.get_text(
                "dict",
                sort=True,
                flags=(
                    pymupdf.TEXTFLAGS_DICT
                    & ~pymupdf.TEXT_PRESERVE_IMAGES
                )
            )

            rects = []

            for block in page_data["blocks"]:

                if block["type"] != 0:

                    continue

                for line in block["lines"]:

                    text = "".join(
                        span["text"]
                        for span in line["spans"]
                    )

                    add_line(out, text)

                    if len(text.strip()) >= 12:

                        rects.append(
                            line["bbox"]
                        )

                    for span in line["spans"]:

                        count = len(
                            span["text"].strip()
                        )

                        total += count

                        if span["size"] < 9:

                            tiny += count

            out.columns |= possible_columns(
                rects,
                page.rect.width
            )

            out.images += len(
                page.get_image_info()
            )

            try:

                out.tables += len(
                    page.find_tables().tables
                )

            except Exception:

                table_unknown = True

    out.small_font_ratio = (
        tiny / total if total else None
    )

    if table_unknown and not out.tables:

        out.tables = None

        out.warnings.append(
            "PDF table detection could not be completed."
        )

    if out.columns:

        out.warnings.append(
            "Possible two-column reading order. "
            "Verify the extracted text."
        )

    return out


def check_docx_zip(data):

    try:

        with ZipFile(BytesIO(data)) as archive:

            info = archive.infolist()

            if (
                len(info) > 2000
                or sum(i.file_size for i in info)
                > 80 * 1024 * 1024
            ):

                raise ValueError(
                    "Word document exceeds the processing limit."
                )

            if "word/document.xml" not in archive.namelist():

                raise ValueError(
                    "File is not a valid DOCX document."
                )

    except BadZipFile as error:

        raise ValueError(
            "File is not a valid DOCX document."
        ) from error


def style_size(style):

    seen = set()

    while (
        style is not None
        and style.style_id not in seen
    ):

        seen.add(style.style_id)

        if style.font.size is not None:

            return style.font.size.pt

        style = style.base_style

    return None


def parse_docx(name, data):

    check_docx_zip(data)

    document = Document(BytesIO(data))

    out = Resume(name, "DOCX")

    out.tables = len(
        document.element.xpath(".//w:tbl")
    )

    out.images = len(
        document.element.xpath(
            ".//w:drawing | .//w:pict"
        )
    )

    out.text_boxes = len(
        document.element.xpath(
            ".//w:txbxContent"
        )
    )

    if out.text_boxes:

        out.warnings.append(
            "Floating text boxes may not be "
            "extracted in reading order."
        )

    paragraphs = []

    def read_blocks(container):

        for block in container.iter_inner_content():

            if isinstance(block, Paragraph):

                paragraphs.append(block)

                styled = (
                    (block.style.name or "").lower()
                    if block.style else ""
                )

                bullet = (
                    bool(
                        block._p.xpath(
                            "./w:pPr/w:numPr"
                        )
                    )
                    or "list" in styled
                )

                add_line(
                    out,
                    block.text,
                    bullet
                )

            else:

                seen = set()

                for row in block.rows:

                    for cell in row.cells:

                        if cell._tc in seen:

                            continue

                        seen.add(cell._tc)

                        read_blocks(cell)

    read_blocks(document)

    for section in document.sections:

        for columns in section._sectPr.xpath(
            "./w:cols"
        ):

            out.columns |= (
                int(
                    columns.get(qn("w:num"), "1")
                ) > 1
                or len(
                    columns.findall(qn("w:col"))
                ) > 1
            )

    headers = []
    footers = []

    for part in document.part.package.parts:

        partname = str(part.partname)

        if re.search(
            r"/word/(?:header|footer)\d*\.xml$",
            partname
        ):

            destination = (
                headers if "/header" in partname
                else footers
            )

            if hasattr(part, "element"):

                destination.extend(
                    item.text or ""
                    for item in part.element.iter(
                        qn("w:t")
                    )
                )

    out.header_text = " ".join(headers)
    out.footer_text = " ".join(footers)

    default_size = None

    defaults = document.styles.element.xpath(
        "./w:docDefaults/w:rPrDefault/w:rPr/w:sz"
    )

    if defaults:

        try:

            default_size = float(
                defaults[0].get(qn("w:val"))
            ) / 2

        except (ValueError, TypeError):

            pass

    total = 0
    known = 0
    tiny = 0

    for paragraph in paragraphs:

        for run in paragraph.runs:

            count = len(run.text.strip())

            total += count

            size = (
                run.font.size.pt
                if run.font.size
                else style_size(run.style)
            )

            if size is None:

                size = style_size(
                    paragraph.style
                )

            if size is None:

                size = default_size

            if size is not None:

                known += count

                if size < 9:

                    tiny += count

    out.small_font_ratio = (
        tiny / known
        if known and known / max(total, 1) >= 0.6
        else None
    )

    return out


def parse_resume(name, data):

    if not data or len(data) > MAX_BYTES:

        raise ValueError(
            "Upload a nonempty file no larger than 10 MB."
        )

    extension = Path(name).suffix.lower()

    if extension == ".pdf":

        if b"%PDF-" not in data[:1024]:

            raise ValueError(
                "File does not appear to be a PDF."
            )

        return parse_pdf(name, data)

    if extension == ".docx":

        return parse_docx(name, data)

    raise ValueError(
        "Only PDF and DOCX files are accepted."
    )
