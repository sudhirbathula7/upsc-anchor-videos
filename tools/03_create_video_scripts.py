from pathlib import Path
import re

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
)


# =========================================================
# PATHS
# =========================================================

ROOT = Path(__file__).resolve().parent.parent

BLUEPRINTS_DIR = ROOT / "02_blueprints"
NCERT_SUMMARIES_DIR = ROOT / "01_ncert_summaries"
VIDEO_SCRIPTS_DIR = ROOT / "03_video_scripts"

TEMP_DIR = ROOT / "temp"
VIDEO_SCRIPT_PROMPTS_DIR = TEMP_DIR / "video_script_prompts"

PROMPTS_DIR = ROOT / "prompts"
VIDEO_SCRIPT_INSTRUCTIONS = (
    PROMPTS_DIR / "video_script_instructions.md"
)


# =========================================================
# HELPERS
# =========================================================

def pretty_name(text):
    return (
        text
        .replace("_", " ")
        .replace("-", " ")
        .strip()
        .title()
    )


def parse_blueprint_filename(file_path):
    """
    Expected filename:
    019_structure_and_layers_of_the_earth.md
    """

    match = re.match(
        r"^(\d+)_(.+)$",
        file_path.stem
    )

    if not match:
        return None

    topic_number = int(match.group(1))
    topic_slug = match.group(2)

    return {
        "number": topic_number,
        "slug": topic_slug,
        "name": pretty_name(topic_slug),
        "file": file_path
    }


def get_blueprints(subject_folder):
    blueprints = []

    md_folder = subject_folder / "md"

    if not md_folder.exists():
        return []

    for file in md_folder.glob("*.md"):
        parsed = parse_blueprint_filename(file)

        if parsed:
            blueprints.append(parsed)

    blueprints.sort(
        key=lambda item: item["number"]
    )

    return blueprints


def slugify(text):
    text = text.lower().strip()
    text = text.replace("–", " ")
    text = text.replace("—", " ")
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s-]+", "_", text)
    return text.strip("_")


def extract_production_type(blueprint_text):
    match = re.search(
        r"##\s+Production Type\s*\n+\s*([A-Z]+)",
        blueprint_text,
        flags=re.IGNORECASE
    )

    if match:
        return match.group(1).strip().upper()

    return "STANDARD"


def get_final_blueprint_body(text):
    placeholder = (
        "PASTE THE FINAL GENERATED BLUEPRINT BELOW THIS LINE."
    )

    if placeholder in text:
        return (
            text.split(placeholder, 1)[1]
            .replace("---", " ")
            .strip()
        )

    for marker in (
        "# 1. CORE IDEA",
        "## 1. CORE IDEA",
        "# 1 CORE IDEA",
        "## 1 CORE IDEA",
    ):
        pos = text.upper().find(marker.upper())

        if pos != -1:
            return text[pos:].strip()

    return ""


def blueprint_is_complete(text):
    body = get_final_blueprint_body(text)

    if not body:
        return False

    word_count = len(
        re.findall(
            r"\b[\w'-]+\b",
            body
        )
    )

    return word_count >= 100


def find_ncert_summary(
    subject_slug,
    topic_number,
    topic_name
):
    """
    Match primarily by topic title because the new production syllabus
    has been renumbered while NCERT summary filenames may still use
    their original NCERT numbers.
    """

    subject_ncert_dir = (
        NCERT_SUMMARIES_DIR
        / subject_slug
        / "md"
    )

    if not subject_ncert_dir.exists():
        print()
        print("ERROR: NCERT summary folder not found.")
        print()
        print("Expected location:")
        print(subject_ncert_dir)
        return None

    files = sorted(
        subject_ncert_dir.glob("*.md")
    )

    target_slug = slugify(topic_name)

    title_matches = []

    for file in files:
        match = re.match(
            r"^\d+_(.+)$",
            file.stem
        )

        if (
            match
            and match.group(1) == target_slug
        ):
            title_matches.append(file)

    if len(title_matches) == 1:
        return title_matches[0]

    if len(title_matches) > 1:
        print()
        print(
            "ERROR: Multiple NCERT summaries "
            "match this topic title:"
        )

        for file in title_matches:
            print(f"- {file.name}")

        return None

    # Fallback for any subject that still uses matching numbers.
    prefix = f"{topic_number:03d}_"

    number_matches = [
        file
        for file in files
        if file.name.startswith(prefix)
    ]

    if len(number_matches) == 1:
        print()
        print(
            "NOTE: NCERT summary matched by topic number "
            "because no exact title match was found."
        )
        return number_matches[0]

    print()
    print(
        "ERROR: Matching NCERT summary "
        "could not be found."
    )
    print()
    print("Selected production topic:")
    print(f"{topic_number}. {topic_name}")
    print()
    print("Expected title match:")
    print(f"*_{target_slug}.md")
    print()
    print("Inside:")
    print(subject_ncert_dir)

    return None


# =========================================================
# BLUEPRINT PDF
# =========================================================

def convert_inline_markdown(text):
    text = re.sub(
        r"&(?![a-zA-Z]+;|#\d+;)",
        "&amp;",
        text
    )

    text = text.replace("<", "&lt;")
    text = text.replace(">", "&gt;")

    text = re.sub(
        r"\*\*(.+?)\*\*",
        r"<b>\1</b>",
        text
    )

    text = re.sub(
        r"(?<!\*)\*(.+?)\*(?!\*)",
        r"<i>\1</i>",
        text
    )

    text = re.sub(
        r"`(.+?)`",
        r"<font name='Courier'>\1</font>",
        text
    )

    return text


def build_pdf_styles():
    base = getSampleStyleSheet()
    styles = {}

    styles["title"] = ParagraphStyle(
        "BlueprintTitle",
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
        "BlueprintHeading2",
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
        "BlueprintHeading3",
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
        "BlueprintBody",
        parent=base["BodyText"],
        fontName="Helvetica",
        fontSize=8.1,
        leading=9.7,
        spaceBefore=0,
        spaceAfter=1.5 * mm,
        textColor=colors.black,
    )

    styles["bullet"] = ParagraphStyle(
        "BlueprintBullet",
        parent=styles["body"],
        leftIndent=3.5 * mm,
        firstLineIndent=-2.5 * mm,
        spaceAfter=0.7 * mm,
    )

    styles["numbered"] = ParagraphStyle(
        "BlueprintNumbered",
        parent=styles["body"],
        leftIndent=4 * mm,
        firstLineIndent=-4 * mm,
        spaceAfter=0.8 * mm,
    )

    styles["flow"] = ParagraphStyle(
        "BlueprintFlow",
        parent=styles["body"],
        fontName="Helvetica-Bold",
        leftIndent=2 * mm,
        rightIndent=2 * mm,
        spaceBefore=1.2 * mm,
        spaceAfter=1.5 * mm,
    )

    return styles


def markdown_to_story(text, styles):
    story = []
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

    for raw_line in text.splitlines():
        line = raw_line.strip()

        if not line:
            flush_paragraph()
            continue

        if (
            "PASTE THE FINAL GENERATED BLUEPRINT BELOW THIS LINE"
            in line.upper()
        ):
            flush_paragraph()
            continue

        if line in ("---", "***", "___"):
            flush_paragraph()
            story.append(
                Spacer(1, 0.8 * mm)
            )
            continue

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
            continue

        if line.startswith("## "):
            flush_paragraph()
            story.append(
                Paragraph(
                    convert_inline_markdown(
                        line[3:].strip()
                    ),
                    styles["heading2"]
                )
            )
            continue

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

        numbered_match = re.match(
            r"^(\d+)\.\s+(.+)$",
            line
        )

        if numbered_match:
            flush_paragraph()
            story.append(
                Paragraph(
                    f"{numbered_match.group(1)}. "
                    + convert_inline_markdown(
                        numbered_match.group(2)
                    ),
                    styles["numbered"]
                )
            )
            continue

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

        paragraph_buffer.append(line)

    flush_paragraph()

    return story


def draw_blueprint_page(canvas, doc):
    canvas.saveState()

    page_width, page_height = A4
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
        "UPSC Anchor | Master Blueprint"
    )

    canvas.drawRightString(
        page_width - 10 * mm,
        7 * mm,
        f"Page {doc.page}"
    )

    canvas.restoreState()


def create_pdf_document(
    pdf_path,
    title
):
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

    column_width = (
        usable_width / 2
    )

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

    document.addPageTemplates(
        [
            PageTemplate(
                id="TwoColumnBlueprint",
                frames=[
                    left_frame,
                    right_frame,
                ],
                onPage=draw_blueprint_page,
            )
        ]
    )

    return document


def generate_blueprint_pdf(
    subject_folder,
    blueprint_file,
    topic_name
):
    pdf_dir = (
        subject_folder / "pdf"
    )

    pdf_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    pdf_file = (
        pdf_dir
        / f"{blueprint_file.stem}.pdf"
    )

    text = blueprint_file.read_text(
        encoding="utf-8"
    )

    styles = build_pdf_styles()

    story = markdown_to_story(
        text,
        styles
    )

    document = create_pdf_document(
        pdf_file,
        topic_name
    )

    document.build(story)

    return pdf_file


# =========================================================
# MAIN
# =========================================================

def main():

    print("\n" + "=" * 60)
    print("      UPSC ANCHOR — CREATE VIDEO CONTENT PLAN")
    print("=" * 60)

    # =====================================================
    # CHECK BLUEPRINTS DIRECTORY
    # =====================================================

    if not BLUEPRINTS_DIR.exists():
        print("\nERROR: 02_blueprints folder not found.")
        print(BLUEPRINTS_DIR)
        return

    # =====================================================
    # SUBJECT SELECTION
    # =====================================================

    subject_folders = sorted(
        folder
        for folder in BLUEPRINTS_DIR.iterdir()
        if folder.is_dir()
    )

    if not subject_folders:
        print("\nERROR: No subject folders found in:")
        print(BLUEPRINTS_DIR)
        return

    print("\nSUBJECTS\n")

    for i, folder in enumerate(
        subject_folders,
        start=1
    ):
        print(
            f"{i}. {pretty_name(folder.name)}"
        )

    try:
        subject_choice = int(
            input("\nEnter subject number: ")
        )
    except ValueError:
        print("\nERROR: Enter a valid number.")
        return

    if (
        subject_choice < 1
        or subject_choice > len(subject_folders)
    ):
        print("\nERROR: Invalid subject.")
        return

    subject_folder = (
        subject_folders[subject_choice - 1]
    )

    subject_slug = subject_folder.name

    subject_name = pretty_name(
        subject_slug
    )

    # =====================================================
    # LOAD BLUEPRINTS
    # =====================================================

    blueprints = get_blueprints(
        subject_folder
    )

    if not blueprints:
        print("\nERROR: No numbered blueprint files found.")
        print("\nExpected folder:")
        print(subject_folder / "md")
        print("\nExpected filename example:")
        print("001_sources_of_information_about_earths_interior.md")
        return

    # =====================================================
    # DISPLAY BLUEPRINTS
    # =====================================================

    print(
        f"\n{subject_name.upper()} BLUEPRINTS"
    )

    print("-" * 60)

    for blueprint in blueprints:
        print(
            f"{blueprint['number']}. "
            f"{blueprint['name']}"
        )

    # =====================================================
    # SELECT BLUEPRINT USING ACTUAL TOPIC NUMBER
    # =====================================================

    try:
        selected_number = int(
            input("\nEnter topic number: ")
        )
    except ValueError:
        print("\nERROR: Enter a valid number.")
        return

    selected_blueprint = None

    for blueprint in blueprints:
        if blueprint["number"] == selected_number:
            selected_blueprint = blueprint
            break

    if selected_blueprint is None:
        print(
            f"\nERROR: Blueprint number "
            f"{selected_number} not found."
        )
        return

    topic_number = selected_blueprint["number"]
    topic_name = selected_blueprint["name"]
    topic_slug = selected_blueprint["slug"]
    blueprint_file = selected_blueprint["file"]

    # =====================================================
    # READ BLUEPRINT
    # =====================================================

    blueprint_text = blueprint_file.read_text(
        encoding="utf-8"
    ).strip()

    if not blueprint_text:
        print("\nERROR: Blueprint file is empty.")
        print(blueprint_file)
        return

    if not blueprint_is_complete(
        blueprint_text
    ):
        print("\nERROR:")
        print(
            "This blueprint Markdown is not "
            "completed yet."
        )
        print("\nBlueprint:")
        print(blueprint_file)
        print(
            "\nPaste the final generated blueprint "
            "into this Markdown file and save it "
            "before running Step 03."
        )
        return

    production_type = (
        extract_production_type(
            blueprint_text
        )
    )

    # =====================================================
    # CREATE / UPDATE BLUEPRINT PDF
    # =====================================================

    try:
        blueprint_pdf_file = (
            generate_blueprint_pdf(
                subject_folder,
                blueprint_file,
                topic_name
            )
        )
    except Exception as exc:
        print()
        print(
            "ERROR: Blueprint PDF could not "
            "be generated."
        )
        print(exc)
        return

    # =====================================================
    # FIND + READ NCERT SUMMARY
    # =====================================================

    ncert_summary_file = find_ncert_summary(
        subject_slug,
        topic_number,
        topic_name
    )

    if ncert_summary_file is None:
        return

    ncert_summary = ncert_summary_file.read_text(
        encoding="utf-8"
    ).strip()

    if not ncert_summary:
        print("\nERROR: NCERT summary file is empty.")
        print(ncert_summary_file)
        return

    # =====================================================
    # CHECK VIDEO SCRIPT INSTRUCTIONS
    # =====================================================

    if not VIDEO_SCRIPT_INSTRUCTIONS.exists():
        print("\nERROR:")
        print("video_script_instructions.md not found.")
        print("\nExpected location:")
        print(VIDEO_SCRIPT_INSTRUCTIONS)
        return

    script_instructions = (
        VIDEO_SCRIPT_INSTRUCTIONS.read_text(
            encoding="utf-8"
        ).strip()
    )

    # =====================================================
    # CREATE TEMP VIDEO SCRIPT DIRECTORY
    # =====================================================

    VIDEO_SCRIPT_PROMPTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    # =====================================================
    # CREATE CONTENT-PLAN PROMPT
    # =====================================================

    numbered_topic_slug = (
        f"{topic_number:03d}_{topic_slug}"
    )

    # =====================================================
    # CREATE PERMANENT VIDEO CONTENT-PLAN FILE
    # =====================================================

    subject_video_scripts_dir = (
        VIDEO_SCRIPTS_DIR / subject_slug
    )

    subject_video_scripts_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    content_plan_file = (
        subject_video_scripts_dir
        / f"{numbered_topic_slug}.md"
    )

    if not content_plan_file.exists():

        content_plan_template = f"""# VIDEO CONTENT PLAN

## Subject
{subject_name}

## Topic Number
{topic_number}

## Topic
{topic_name}

## Production Type
{production_type}

---

PASTE THE FINAL GENERATED VIDEO CONTENT PLAN BELOW THIS LINE.

---
"""

        content_plan_file.write_text(
            content_plan_template,
            encoding="utf-8"
        )

        content_plan_status = "CREATED"

    else:

        content_plan_status = "ALREADY EXISTS"

    prompt_file = (
        VIDEO_SCRIPT_PROMPTS_DIR
        / f"{numbered_topic_slug}_video_scripts_prompt.txt"
    )

    generated_prompt = f"""# UPSC ANCHOR — VIDEO CONTENT PLAN TASK

SUBJECT: {subject_name}

TOPIC NUMBER: {topic_number}

TOPIC: {topic_name}

PRODUCTION TYPE: {production_type}


============================================================
IMPORTANT — INPUTS ARE ALREADY FIXED
============================================================

The SUBJECT, TOPIC NUMBER and TOPIC above are already supplied.

DO NOT ask the user for the subject or topic.
DO NOT ask for the NCERT summary.
DO NOT ask for the Master Blueprint.
DO NOT wait for another message.

All required source material is attached below.


============================================================
NCERT TOPIC SUMMARY
============================================================

SOURCE FILE:
{ncert_summary_file}

{ncert_summary}


============================================================
MASTER KNOWLEDGE BLUEPRINT
============================================================

SOURCE FILE:
{blueprint_file}

{blueprint_text}


============================================================
VIDEO SCRIPT / CONTENT-PLAN ENGINE
============================================================

{script_instructions}


============================================================
CURRENT TASK — CONTENT PLAN FIRST
============================================================

Subject: {subject_name}
Topic Number: {topic_number}
Topic: {topic_name}

Use BOTH the NCERT summary and the Master Knowledge Blueprint.

At this stage, generate VIDEO CANDIDATES / CONTENT PLAN ONLY.

DO NOT write the final 60-second narration scripts yet.

The purpose is NOT to maximise the number of videos.
The purpose is to identify the minimum number of distinct,
high-quality videos that are genuinely worth producing.


============================================================
NCERT RELATIONSHIP
============================================================

For every proposed video, classify it as exactly one of:

DIRECT NCERT
- The central learning idea is explicitly supported by the supplied
  NCERT summary.

RELATED NCERT
- The central idea is closely connected to the NCERT foundation and
  materially improves understanding of the syllabus topic.

EXTENSION
- The central idea goes beyond the supplied NCERT summary but is
  useful for UPSC understanding, application, linkage or enrichment.

Do not label extension knowledge as NCERT.


============================================================
120-POINT PRIORITY RATING
============================================================

For EACH proposed video, show three component scores.

A. NCERT RELEVANCE — /40
Evaluate:
1. Directness of NCERT coverage
2. Importance within the NCERT topic
3. Value for understanding the NCERT concept
4. Revision / recall usefulness

Score this component:
40 = exceptionally strong
30 = strong
20 = moderate
10 = weak

B. UPSC EXAM RELEVANCE — /40
Evaluate:
1. Prelims usefulness
2. Mains usefulness
3. Conceptual importance for the syllabus
4. PYQ / exam-style applicability where supported

Score this component:
40 = exceptionally strong
30 = strong
20 = moderate
10 = weak

C. CURRENT-AFFAIRS RELEVANCE — /40
Evaluate relevance to meaningful developments during the
PREVIOUS 3 MONTHS from the date the prompt is being executed.

Check:
1. Direct recent event relevance
2. Explanatory value for recent events
3. UPSC current-affairs linkage
4. Recency / significance of the connection

Score this component:
40 = exceptionally strong
30 = strong
20 = moderate
10 = weak

IMPORTANT:
Current-affairs relevance must be based on actual verified recent
information available to you at execution time.

Do not invent an event, date, disaster, report or current-affairs
connection merely to increase the score.

If current information cannot be verified, say:
CURRENT-AFFAIRS VERIFICATION REQUIRED

and score conservatively.


============================================================
TOTAL + DECISION
============================================================

TOTAL SCORE = NCERT + UPSC + CURRENT AFFAIRS

Maximum = 120

Decision rule:

80–120 = PRODUCE
Below 80 = RESERVE

The total score must be displayed prominently for every video.

Rank the candidates primarily by total score, while also preventing
duplicate or overlapping videos.

A lower-scoring idea may remain in RESERVE even if it is interesting.


============================================================
PRODUCTION-TYPE VIDEO RULE
============================================================

This topic is classified as:

{production_type}

Apply the classification before deciding video count.

SERIES
- Usually 2–5 genuinely distinct videos.
- Use fewer when sufficient.
- Every video must own a separate UPSC-useful teaching question.

SINGLE
- Produce ONE primary standalone video.
- Do not manufacture extra videos from minor sub-points.

MERGE
- Do not treat this as a normal standalone production topic.
- Identify the strongest related/parent topic where it belongs.
- Keep any candidate output architecture-focused and concise.

BUNDLE
- Do not create a dedicated series.
- Preserve the compact syllabus point for a coherent revision or
  miscellaneous bundle.
- Assume roughly 1–2 visuals for this concept inside that bundle.

For every category:
- no filler;
- no repeated teaching ownership;
- no splitting unless it materially improves UPSC understanding.


============================================================
REQUIRED OUTPUT FOR EACH VIDEO
============================================================

Include:

Video ID
Working Title
Core Question
Hook
Core Explanation
Payoff / "I Didn't Know That" Moment
UPSC Value
Primary Visual
Memory Opportunity
NCERT Relationship: DIRECT NCERT / RELATED NCERT / EXTENSION
NCERT Score: __/40
UPSC Score: __/40
Current Affairs Score: __/40
TOTAL SCORE: __/120
Decision: PRODUCE / RESERVE
Save Potential: HIGH / MEDIUM / LOW
Visual Potential: HIGH / MEDIUM / LOW
Priority: A / B / C


============================================================
FINAL OUTPUT SECTIONS
============================================================

Return only:

1. 60-SECOND CONTENT PLAN
2. PRODUCTION ORDER — only videos scoring 80 or above
3. RESERVE LIST — videos scoring below 80
4. COVERAGE CHECK

Do NOT write final narration scripts yet.
Do NOT explain your process.
Do NOT ask for additional inputs.
"""

    prompt_file.write_text(
        generated_prompt,
        encoding="utf-8"
    )

    # =====================================================
    # RESULT
    # =====================================================

    print("\n" + "=" * 60)
    print("READY")
    print("=" * 60)

    print(f"\nSubject      : {subject_name}")
    print(f"Topic Number : {topic_number}")
    print(f"Topic        : {topic_name}")

    print("\nNCERT Summary:")
    print(ncert_summary_file)

    print("\nBlueprint Markdown:")
    print(blueprint_file)

    print(
        "\nBlueprint PDF [CREATED / UPDATED]:"
    )
    print(blueprint_pdf_file)

    print(
        f"\nProduction Type: {production_type}"
    )

    print(
        f"\nVideo Content Plan [{content_plan_status}]:"
    )
    print(content_plan_file)

    print("\nVideo Content-Plan Prompt:")
    print(prompt_file)

    print("\nNEXT:")
    print(
        "1. Open the generated prompt inside "
        "temp/video_script_prompts."
    )
    print(
        "2. Copy the entire prompt into ChatGPT."
    )
    print(
        "3. ChatGPT will generate the rated content plan only."
    )
    print(
        "4. Paste the returned content plan into:"
    )
    print(content_plan_file)
    print(
        "5. Save that file before running "
        "04_create_individual_video_files.py."
    )


# =========================================================
# RUN
# =========================================================

if __name__ == "__main__":
    main()