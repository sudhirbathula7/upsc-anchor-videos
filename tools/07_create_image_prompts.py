from pathlib import Path
import re


# =========================================================
# PATHS
# =========================================================

ROOT = Path(__file__).resolve().parent.parent

STORYBOARDS_DIR = ROOT / "04_storyboards"

PROMPTS_DIR = ROOT / "prompts"
IMAGE_PROMPT_INSTRUCTIONS = (
    PROMPTS_DIR / "image_prompt_instructions.md"
)

TEMP_DIR = ROOT / "temp"
IMAGE_PROMPTS_DIR = (
    TEMP_DIR / "image_prompts"
)

FINAL_IMAGE_PROMPTS_DIR = ROOT / "05_image_prompts"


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


def parse_topic_folder(folder):
    """
    Expected:
    019_structure_and_layers_of_the_earth
    """

    match = re.match(
        r"^(\d+)_(.+)$",
        folder.name
    )

    if not match:
        return None

    return {
        "number": int(match.group(1)),
        "slug": match.group(2),
        "name": pretty_name(match.group(2)),
        "folder": folder,
    }


def get_subject_folders():
    if not STORYBOARDS_DIR.exists():
        return []

    return sorted(
        folder
        for folder in STORYBOARDS_DIR.iterdir()
        if folder.is_dir()
    )


def get_topic_folders(subject_folder):
    topics = []

    for folder in subject_folder.iterdir():

        if not folder.is_dir():
            continue

        parsed = parse_topic_folder(folder)

        if parsed:
            topics.append(parsed)

    return sorted(
        topics,
        key=lambda item: item["number"]
    )


def extract_video_id(text, file_path):
    match = re.search(
        r"\*\*Video ID:\*\*\s*([A-Za-z0-9_-]+)",
        text,
        flags=re.IGNORECASE
    )

    if match:
        return match.group(1)

    match = re.search(
        r"^#\s+([A-Za-z0-9_-]+)\s+[—-]",
        text,
        flags=re.MULTILINE
    )

    if match:
        return match.group(1)

    match = re.search(
        r"(GEO-[A-Za-z0-9_-]+)",
        file_path.stem,
        flags=re.IGNORECASE
    )

    if match:
        return match.group(1)

    return file_path.stem.replace(
        "_storyboard",
        ""
    )


def extract_title(text):
    match = re.search(
        r"\*\*Working Title:\*\*\s*(.+)",
        text,
        flags=re.IGNORECASE
    )

    if match:
        return match.group(1).strip()

    match = re.search(
        r"Working Title:\s*(.+)",
        text,
        flags=re.IGNORECASE
    )

    if match:
        return match.group(1).strip()

    match = re.search(
        r"\*\*([A-Za-z0-9_-]+)\s+[—-]\s+(.+?)\*\*",
        text
    )

    if match:
        return match.group(2).strip()

    return "Untitled Video"


def extract_final_storyboard(text):
    """
    Supports both:
    1. automatically created storyboard template
    2. a file containing the storyboard directly
    """

    placeholder = (
        "PASTE THE GENERATED STORYBOARD BELOW THIS LINE."
    )

    marker_match = re.search(
        r"(?im)^\s*(?:\*\*)?\s*#\s*FINAL\s+STORYBOARD\s*(?:\*\*)?\s*$",
        text
    )

    if marker_match:

        section = text[
            marker_match.end():
        ].strip()

        section = section.replace(
            placeholder,
            ""
        ).strip()

        section = re.sub(
            r"^\s*(?:---+\s*)+",
            "",
            section
        ).strip()

        if len(section) >= 200:
            return section

        return None

    # If no template marker exists, accept a direct storyboard
    # only when it clearly contains BOOK-PAGE STORYBOARD and pages.
    if (
        "BOOK-PAGE STORYBOARD" in text.upper()
        and re.search(
            r"(?im)^\s*(?:\*\*)?\s*(?:#{1,6}\s*)?PAGE\s+\d+\b",
            text
        )
    ):
        return text.strip()

    return None


def count_master_pages(storyboard):
    pages = re.findall(
        r"(?im)^\s*(?:\*\*)?\s*(?:#{1,6}\s*)?PAGE\s+(\d+)\b",
        storyboard
    )

    return len(pages)


def get_completed_storyboards(topic_folder):
    storyboards = []

    for file in topic_folder.glob(
        "*_storyboard.md"
    ):

        text = file.read_text(
            encoding="utf-8"
        )

        final_storyboard = extract_final_storyboard(
            text
        )

        if not final_storyboard:
            continue

        video_id = extract_video_id(
            text,
            file
        )

        title = extract_title(
            final_storyboard
        )

        page_count = count_master_pages(
            final_storyboard
        )

        if page_count == 0:
            continue

        storyboards.append(
            {
                "file": file,
                "text": text,
                "storyboard": final_storyboard,
                "video_id": video_id,
                "title": title,
                "page_count": page_count,
            }
        )

    storyboards.sort(
        key=lambda item: item["video_id"]
    )

    return storyboards


# =========================================================
# MAIN
# =========================================================

def main():

    print()
    print("=" * 68)
    print(
        "       UPSC ANCHOR — CREATE IMAGE PROMPT TASK"
    )
    print("=" * 68)

    # =====================================================
    # CHECK IMAGE PROMPT INSTRUCTIONS
    # =====================================================

    if not IMAGE_PROMPT_INSTRUCTIONS.exists():

        print()
        print(
            "ERROR: image_prompt_instructions.md not found."
        )

        print()
        print("Expected location:")
        print(
            IMAGE_PROMPT_INSTRUCTIONS
        )

        return

    image_instructions = (
        IMAGE_PROMPT_INSTRUCTIONS
        .read_text(
            encoding="utf-8"
        )
        .strip()
    )

    # =====================================================
    # SUBJECT
    # =====================================================

    subject_folders = get_subject_folders()

    if not subject_folders:

        print()
        print(
            "ERROR: No storyboard subject folders found in:"
        )
        print(
            STORYBOARDS_DIR
        )

        return

    print()
    print("SUBJECTS")
    print("-" * 68)

    for index, folder in enumerate(
        subject_folders,
        start=1
    ):

        print(
            f"{index}. "
            f"{pretty_name(folder.name)}"
        )

    try:

        subject_choice = int(
            input(
                "\nEnter subject number: "
            )
        )

    except ValueError:

        print()
        print(
            "ERROR: Enter a valid number."
        )

        return

    if not (
        1 <= subject_choice
        <= len(subject_folders)
    ):

        print()
        print(
            "ERROR: Invalid subject number."
        )

        return

    subject_folder = (
        subject_folders[
            subject_choice - 1
        ]
    )

    subject_slug = subject_folder.name
    subject_name = pretty_name(
        subject_slug
    )

    # =====================================================
    # TOPIC
    # =====================================================

    topics = get_topic_folders(
        subject_folder
    )

    if not topics:

        print()
        print(
            "ERROR: No storyboard topic folders found."
        )

        return

    print()
    print(
        f"{subject_name.upper()} STORYBOARD TOPICS"
    )
    print("-" * 68)

    for topic in topics:

        print(
            f"{topic['number']}. "
            f"{topic['name']}"
        )

    try:

        selected_number = int(
            input(
                "\nEnter topic number: "
            )
        )

    except ValueError:

        print()
        print(
            "ERROR: Enter a valid topic number."
        )

        return

    topic = next(
        (
            item
            for item in topics
            if item["number"]
            == selected_number
        ),
        None
    )

    if topic is None:

        print()
        print(
            f"ERROR: Topic "
            f"{selected_number} not found."
        )

        return

    # =====================================================
    # COMPLETED STORYBOARDS
    # =====================================================

    storyboards = get_completed_storyboards(
        topic["folder"]
    )

    if not storyboards:

        print()
        print(
            "ERROR: No completed storyboard files found."
        )
        print()
        print(
            "Paste the generated storyboard beneath "
            "'# FINAL STORYBOARD' in the storyboard file."
        )

        return

    print()
    print(
        f"TOPIC {topic['number']:03d} — "
        f"{topic['name']}"
    )

    print()
    print("COMPLETED STORYBOARDS")
    print("-" * 68)

    for index, storyboard in enumerate(
        storyboards,
        start=1
    ):

        print(
            f"{index:02d}. "
            f"{storyboard['video_id']} | "
            f"{storyboard['page_count']} pages | "
            f"{storyboard['title']}"
        )

    try:

        storyboard_choice = int(
            input(
                "\nEnter storyboard number: "
            )
        )

    except ValueError:

        print()
        print(
            "ERROR: Enter a valid number."
        )

        return

    if not (
        1 <= storyboard_choice
        <= len(storyboards)
    ):

        print()
        print(
            "ERROR: Invalid storyboard number."
        )

        return

    selected = (
        storyboards[
            storyboard_choice - 1
        ]
    )

    # =====================================================
    # CREATE IMAGE PROMPT TASK
    # =====================================================

    output_dir = (
        IMAGE_PROMPTS_DIR
        / subject_slug
        / (
            f"{topic['number']:03d}_"
            f"{topic['slug']}"
        )
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    output_file = (
        output_dir
        / (
            f"{selected['video_id']}"
            f"_image_prompt_task.txt"
        )
    )

    generated_prompt = f"""# UPSC ANCHOR — IMAGE PROMPT GENERATION TASK

SUBJECT: {subject_name}

TOPIC NUMBER: {topic["number"]}

TOPIC: {topic["name"]}

VIDEO ID: {selected["video_id"]}

WORKING TITLE: {selected["title"]}

MASTER STORYBOARD PAGES: {selected["page_count"]}


============================================================
APPROVED BOOK-PAGE STORYBOARD
============================================================

SOURCE:
{selected["file"]}

{selected["storyboard"]}


============================================================
IMAGE PROMPT INSTRUCTIONS
============================================================

{image_instructions}


============================================================
CURRENT TASK
============================================================

Convert the approved storyboard above into the final IMAGE PROMPT SET.

Create exactly {selected["page_count"]} image-generation prompts:
one prompt for each storyboard master page.

The storyboard is locked.

Do not rewrite the teaching sequence.
Do not create additional pages.
Do not create animation frames.
Do not create narration.
Do not explain your process.

Every page must use the locked UPSC Anchor visual identity:

- 9:16 vertical portrait
- premium illustrated educational-book page
- light warm ivory / soft off-white background
- very subtle paper grain
- substantially less yellow/sepia than the original reference
- strong dominant educational illustration
- concise on-page text
- mobile-readable composition
- consistent recurring assets across pages
- animation-aware layout

Return ONLY the IMAGE PROMPT SET in the exact format required by
image_prompt_instructions.md.
"""

    output_file.write_text(
        generated_prompt,
        encoding="utf-8"
    )

    # =====================================================
    # CREATE FINAL IMAGE-PROMPT OUTPUT FILE
    # =====================================================

    final_output_dir = (
        FINAL_IMAGE_PROMPTS_DIR
        / subject_slug
        / (
            f"{topic['number']:03d}_"
            f"{topic['slug']}"
        )
    )

    final_output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    final_output_file = (
        final_output_dir
        / (
            f"{selected['video_id']}"
            f"_image_prompts.md"
        )
    )

    if not final_output_file.exists():

        final_template = f"""# {selected["video_id"]} — IMAGE PROMPTS

## Subject

**{subject_name}**

## Topic

**{topic["number"]:03d} — {topic["name"]}**

## Video

**{selected["video_id"]} — {selected["title"]}**

## Master Pages

**{selected["page_count"]}**

## Status

**IMAGE PROMPTS PENDING**

---

# FINAL IMAGE PROMPT SET

PASTE THE GENERATED IMAGE PROMPT SET BELOW THIS LINE.

---
"""

        final_output_file.write_text(
            final_template,
            encoding="utf-8"
        )

        final_file_status = "CREATED"

    else:

        final_file_status = "ALREADY EXISTS"

    # =====================================================
    # RESULT
    # =====================================================

    print()
    print("=" * 68)
    print("READY")
    print("=" * 68)

    print()
    print("Selected Storyboard:")
    print(
        selected["file"]
    )

    print()
    print(
        f"Master Pages: "
        f"{selected['page_count']}"
    )

    print()
    print("Image Prompt Task:")
    print(
        output_file
    )

    print()
    print(
        f"Image Prompt Output File ({final_file_status}):"
    )
    print(
        final_output_file
    )

    print()
    print("NEXT:")
    print(
        "1. Open the generated file inside "
        "temp/image_prompts."
    )
    print(
        "2. Copy the entire task into ChatGPT."
    )
    print(
        "3. ChatGPT will return one detailed "
        "image-generation prompt per master page."
    )
    print(
        "4. Paste the returned IMAGE PROMPT SET into:"
    )
    print(
        final_output_file
    )
    print(
        "5. Save the file. Then generate the "
        "master images page by page."
    )


# =========================================================
# RUN
# =========================================================

if __name__ == "__main__":
    main()