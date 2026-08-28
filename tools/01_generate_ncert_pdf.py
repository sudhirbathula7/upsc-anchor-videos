from pathlib import Path
import re
import os
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    PageTemplate,
    Paragraph,
    Spacer,
    HRFlowable,
)


# ============================================================
# PATHS
# ============================================================

ROOT = Path(__file__).resolve().parent.parent

NCERT_SUMMARIES_DIR = ROOT / "01_ncert_summaries"


# ============================================================
# HELPERS
# ============================================================

def pretty_name(text):
    return (
        text.replace("_", " ")
        .replace("-", " ")
        .strip()
        .title()
    )


def get_subject_folders():

    if not NCERT_SUMMARIES_DIR.exists():
        return []

    subjects = []

    for folder in NCERT_SUMMARIES_DIR.iterdir():

        if (
            folder.is_dir()
            and (folder / "md").exists()
        ):
            subjects.append(folder)

    return sorted(subjects)


def parse_topic_file(file_path):
    """
    Expected filename:

    001_geography_as_a_discipline.md
    """

    match = re.match(
        r"^(\d+)_(.+)$",
        file_path.stem
    )

    if not match:
        return None

    return {
        "number": int(match.group(1)),
        "slug": match.group(2),
        "name": pretty_name(match.group(2)),
        "file": file_path,
    }


def get_topics(subject_folder):

    md_folder = subject_folder / "md"

    topics = []

    for file in md_folder.glob("*.md"):

        parsed = parse_topic_file(file)

        if parsed:
            topics.append(parsed)

    return sorted(
        topics,
        key=lambda item: item["number"]
    )


# ============================================================
# INLINE MARKDOWN
# ============================================================

def convert_inline_markdown(text):

    # Escape ampersands that are not already entities
    text = re.sub(
        r"&(?![a-zA-Z]+;|#\d+;)",
        "&amp;",
        text
    )

    text = text.replace("<", "&lt;")
    text = text.replace(">", "&gt;")

    # Bold
    text = re.sub(
        r"\*\*(.+?)\*\*",
        r"<b>\1</b>",
        text
    )

    # Italics
    text = re.sub(
        r"(?<!\*)\*(.+?)\*(?!\*)",
        r"<i>\1</i>",
        text
    )

    # Inline code
    text = re.sub(
        r"`(.+?)`",
        r"<font name='Courier'>\1</font>",
        text
    )

    return text


# ============================================================
# STYLES
# ============================================================

def build_styles():

    base = getSampleStyleSheet()

    styles = {}

    styles["title"] = ParagraphStyle(
        "NCERTTitle",
        parent=base["Title"],
        fontName="Helvetica-Bold",
        fontSize=13.5,
        leading=15.5,
        alignment=TA_CENTER,
        spaceBefore=0,
        spaceAfter=4 * mm,
        textColor=colors.black,
    )

    styles["heading2"] = ParagraphStyle(
        "NCERTHeading2",
        parent=base["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=9.7,
        leading=11.2,
        spaceBefore=2.5 * mm,
        spaceAfter=1.2 * mm,
        keepWithNext=True,
        textColor=colors.black,
    )

    styles["heading3"] = ParagraphStyle(
        "NCERTHeading3",
        parent=base["Heading3"],
        fontName="Helvetica-Bold",
        fontSize=8.8,
        leading=10,
        spaceBefore=2 * mm,
        spaceAfter=0.8 * mm,
        keepWithNext=True,
        textColor=colors.black,
    )

    styles["body"] = ParagraphStyle(
        "NCERTBody",
        parent=base["BodyText"],
        fontName="Helvetica",
        fontSize=8.1,
        leading=9.7,
        spaceBefore=0,
        spaceAfter=1.5 * mm,
        textColor=colors.black,
    )

    styles["bullet"] = ParagraphStyle(
        "NCERTBullet",
        parent=styles["body"],
        leftIndent=3.5 * mm,
        firstLineIndent=-2.5 * mm,
        spaceAfter=0.7 * mm,
    )

    styles["numbered"] = ParagraphStyle(
        "NCERTNumbered",
        parent=styles["body"],
        leftIndent=4 * mm,
        firstLineIndent=-4 * mm,
        spaceAfter=0.8 * mm,
    )

    styles["flow"] = ParagraphStyle(
        "NCERTFlow",
        parent=styles["body"],
        fontName="Helvetica-Bold",
        leftIndent=2 * mm,
        rightIndent=2 * mm,
        spaceBefore=1.2 * mm,
        spaceAfter=1.5 * mm,
    )

    styles["source"] = ParagraphStyle(
        "NCERTSource",
        parent=styles["body"],
        fontSize=7.4,
        leading=8.7,
        spaceAfter=0.8 * mm,
    )

    return styles


# ============================================================
# MARKDOWN TO REPORTLAB
# ============================================================

def markdown_to_story(text, styles):

    story = []

    lines = text.splitlines()

    paragraph_buffer = []

    def flush_paragraph():

        nonlocal paragraph_buffer

        if not paragraph_buffer:
            return

        paragraph_text = " ".join(
            part.strip()
            for part in paragraph_buffer
        )

        if paragraph_text:

            story.append(
                Paragraph(
                    convert_inline_markdown(
                        paragraph_text
                    ),
                    styles["body"]
                )
            )

        paragraph_buffer = []

    in_source_section = False

    for raw_line in lines:

        line = raw_line.strip()

        # Blank line
        if not line:

            flush_paragraph()
            continue

        # Ignore markdown separators
        if line in ("---", "***", "___"):

            flush_paragraph()

            story.append(
                Spacer(1, 0.8 * mm)
            )

            continue

        # H1
        if line.startswith("# "):

            flush_paragraph()

            story.append(
                Paragraph(
                    convert_inline_markdown(
                        line[2:].strip()
                    ),
                    styles["title"]
                )
            )

            in_source_section = False
            continue

        # H2
        if line.startswith("## "):

            flush_paragraph()

            heading = line[3:].strip()

            story.append(
                Paragraph(
                    convert_inline_markdown(
                        heading
                    ),
                    styles["heading2"]
                )
            )

            in_source_section = (
                heading.lower()
                .startswith("ncert source")
            )

            continue

        # H3
        if line.startswith("### "):

            flush_paragraph()

            story.append(
                Paragraph(
                    convert_inline_markdown(
                        line[4:].strip()
                    ),
                    styles["heading3"]
                )
            )

            continue

        # Bullet
        if line.startswith("- "):

            flush_paragraph()

            story.append(
                Paragraph(
                    "• "
                    + convert_inline_markdown(
                        line[2:].strip()
                    ),
                    styles["bullet"]
                )
            )

            continue

        # Numbered item
        numbered_match = re.match(
            r"^(\d+)\.\s+(.+)$",
            line
        )

        if numbered_match:

            flush_paragraph()

            number = numbered_match.group(1)
            content = numbered_match.group(2)

            story.append(
                Paragraph(
                    f"{number}. "
                    + convert_inline_markdown(content),
                    styles["numbered"]
                )
            )

            continue

        # Simple tree / flow / arrow lines
        if (
            "→" in line
            or line.startswith("├")
            or line.startswith("└")
            or line.startswith("│")
        ):

            flush_paragraph()

            story.append(
                Paragraph(
                    convert_inline_markdown(line),
                    styles["flow"]
                )
            )

            continue

        # Source lines
        if in_source_section:

            flush_paragraph()

            story.append(
                Paragraph(
                    convert_inline_markdown(line),
                    styles["source"]
                )
            )

            continue

        # Normal paragraph
        paragraph_buffer.append(line)

    flush_paragraph()

    return story


# ============================================================
# PAGE DRAWING
# ============================================================

def draw_page(canvas, doc):

    canvas.saveState()

    page_width, page_height = A4

    # Vertical centre divider
    centre_x = page_width / 2

    canvas.setStrokeColor(
        colors.HexColor("#D0D0D0")
    )

    canvas.setLineWidth(0.35)

    canvas.line(
        centre_x,
        13 * mm,
        centre_x,
        page_height - 11 * mm,
    )

    # Footer
    canvas.setFont(
        "Helvetica",
        6.8
    )

    canvas.setFillColor(
        colors.HexColor("#555555")
    )

    canvas.drawString(
        10 * mm,
        7 * mm,
        "UPSC Anchor | NCERT Summary"
    )

    canvas.drawRightString(
        page_width - 10 * mm,
        7 * mm,
        f"Page {doc.page}"
    )

    canvas.restoreState()


# ============================================================
# PDF DOCUMENT
# ============================================================

def create_document(pdf_path, title):

    page_width, page_height = A4

    outer_margin = 10 * mm
    top_margin = 10 * mm
    bottom_margin = 13 * mm

    gutter = 7 * mm

    usable_width = (
        page_width
        - (2 * outer_margin)
        - gutter
    )

    column_width = usable_width / 2

    frame_height = (
        page_height
        - top_margin
        - bottom_margin
    )

    left_frame = Frame(
        outer_margin,
        bottom_margin,
        column_width,
        frame_height,
        leftPadding=1 * mm,
        rightPadding=2 * mm,
        topPadding=1 * mm,
        bottomPadding=1 * mm,
        id="left_column",
    )

    right_frame = Frame(
        outer_margin
        + column_width
        + gutter,
        bottom_margin,
        column_width,
        frame_height,
        leftPadding=2 * mm,
        rightPadding=1 * mm,
        topPadding=1 * mm,
        bottomPadding=1 * mm,
        id="right_column",
    )

    document = BaseDocTemplate(
        str(pdf_path),
        pagesize=A4,
        title=title,
        author="UPSC Anchor",
        leftMargin=outer_margin,
        rightMargin=outer_margin,
        topMargin=top_margin,
        bottomMargin=bottom_margin,
    )

    page_template = PageTemplate(
        id="TwoColumnNCERT",
        frames=[
            left_frame,
            right_frame,
        ],
        onPage=draw_page,
    )

    document.addPageTemplates(
        [page_template]
    )

    return document


# ============================================================
# GENERATE PDF
# ============================================================

def generate_pdf(
    subject_folder,
    topic
):

    md_file = topic["file"]

    pdf_folder = (
        subject_folder / "pdf"
    )

    pdf_folder.mkdir(
        parents=True,
        exist_ok=True
    )

    pdf_file = (
        pdf_folder
        / f"{md_file.stem}.pdf"
    )

    text = md_file.read_text(
        encoding="utf-8"
    )

    styles = build_styles()

    story = markdown_to_story(
        text,
        styles
    )

    document = create_document(
        pdf_file,
        topic["name"]
    )

    document.build(story)

    return pdf_file


# ============================================================
# MAIN
# ============================================================

def main():

    print()
    print("=" * 64)
    print("       UPSC ANCHOR - NCERT SUMMARY PDF GENERATOR")
    print("=" * 64)

    subjects = get_subject_folders()

    if not subjects:
        print("\nERROR: No NCERT summary subjects found.")
        print("\nExpected structure:")
        print("\n01_ncert_summaries/")
        print("  geography/")
        print("    md/")
        print("    pdf/")
        return

    print("\nSUBJECTS")
    print("-" * 64)

    for index, subject in enumerate(subjects, start=1):
        print(f"{index}. {pretty_name(subject.name)}")

    try:
        subject_choice = int(input("\nEnter subject number: "))
    except ValueError:
        print("\nERROR: Enter a valid number.")
        return

    if not (1 <= subject_choice <= len(subjects)):
        print("\nERROR: Invalid subject number.")
        return

    subject_folder = subjects[subject_choice - 1]
    subject_name = pretty_name(subject_folder.name)
    topics = get_topics(subject_folder)

    if not topics:
        print("\nERROR: No numbered Markdown summary files found.")
        print("\nExpected location:")
        print(subject_folder / "md")
        return

    print()
    print(f"{subject_name.upper()} - NCERT SUMMARIES")
    print("-" * 64)
    print(f"Found {len(topics)} numbered Markdown summaries.")
    print()
    print("1. Generate ONE PDF")
    print("2. Generate ALL PDFs")

    try:
        mode = int(input("\nEnter option (1 or 2): "))
    except ValueError:
        print("\nERROR: Enter 1 or 2.")
        return

    if mode == 1:
        print()
        for topic in topics:
            print(f"{topic['number']:03d}. {topic['name']}")

        try:
            topic_number = int(input("\nEnter topic number: "))
        except ValueError:
            print("\nERROR: Enter a valid topic number.")
            return

        selected_topic = next(
            (topic for topic in topics if topic["number"] == topic_number),
            None,
        )

        if selected_topic is None:
            print(f"\nERROR: Topic {topic_number} was not found.")
            return

        print("\nGenerating compact two-column PDF...")
        pdf_file = generate_pdf(subject_folder, selected_topic)

        print("\n" + "=" * 64)
        print("PDF CREATED")
        print("=" * 64)
        print(
            f"\nTopic : {selected_topic['number']:03d} - "
            f"{selected_topic['name']}"
        )
        print(f"\nSource:\n{selected_topic['file']}")
        print(f"\nPDF:\n{pdf_file}")

        try:
            os.startfile(str(pdf_file))
            print("\nOpening PDF...")
        except Exception as e:
            print("\nPDF was created successfully,")
            print("but it could not be opened automatically.")
            print(f"Reason: {e}")

    elif mode == 2:
        print()
        print("Generating ALL PDFs...")
        print("-" * 64)

        created = []
        failed = []

        for index, topic in enumerate(topics, start=1):
            label = f"{topic['number']:03d} - {topic['name']}"
            try:
                pdf_file = generate_pdf(subject_folder, topic)
                created.append(pdf_file)
                print(f"[{index:02d}/{len(topics):02d}] OK     {label}")
            except Exception as e:
                failed.append((topic, e))
                print(f"[{index:02d}/{len(topics):02d}] FAILED {label}")
                print(f"             {e}")

        pdf_folder = subject_folder / "pdf"

        print("\n" + "=" * 64)
        print("BATCH PDF GENERATION COMPLETE")
        print("=" * 64)
        print(f"\nCreated : {len(created)}")
        print(f"Failed  : {len(failed)}")
        print(f"Total   : {len(topics)}")
        print(f"\nPDF folder:\n{pdf_folder}")

        if failed:
            print("\nFAILED TOPICS")
            print("-" * 64)
            for topic, error in failed:
                print(
                    f"{topic['number']:03d} - {topic['name']}: {error}"
                )
        else:
            print("\nAll PDFs were generated successfully.")

        # Open the output folder once instead of opening 70 PDFs.
        try:
            os.startfile(str(pdf_folder))
            print("\nOpening PDF folder...")
        except Exception as e:
            print("\nPDFs were created, but the folder could not be opened.")
            print(f"Reason: {e}")

    else:
        print("\nERROR: Enter 1 or 2.")


# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":
    main()
