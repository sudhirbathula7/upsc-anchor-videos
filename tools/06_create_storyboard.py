from pathlib import Path
import re


# =========================================================
# PATHS
# =========================================================

ROOT = Path(__file__).resolve().parent.parent

VIDEO_SCRIPTS_DIR = ROOT / "03_video_scripts"
BLUEPRINTS_DIR = ROOT / "02_blueprints"
NCERT_SUMMARIES_DIR = ROOT / "01_ncert_summaries"

PROMPTS_DIR = ROOT / "prompts"
STORYBOARD_INSTRUCTIONS = (
    PROMPTS_DIR / "storyboard_instructions.md"
)

TEMP_DIR = ROOT / "temp"
STORYBOARD_PROMPTS_DIR = (
    TEMP_DIR / "storyboard_prompts"
)

STORYBOARDS_DIR = ROOT / "04_storyboards"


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
    if not VIDEO_SCRIPTS_DIR.exists():
        return []

    return sorted(
        folder
        for folder in VIDEO_SCRIPTS_DIR.iterdir()
        if folder.is_dir()
    )


def get_topic_folders(subject_folder):
    topics = []

    for folder in subject_folder.iterdir():

        if not folder.is_dir():
            continue

        parsed = parse_topic_folder(
            folder
        )

        if parsed:
            topics.append(parsed)

    return sorted(
        topics,
        key=lambda item: item["number"]
    )


def extract_score(text, file_path):
    """
    Extract the real content-plan score robustly.

    Supported examples:

    **TOTAL SCORE:** 80/120
    # **TOTAL SCORE: 80/120**
    ## **TOTAL SCORE: 80/120**
    TOTAL SCORE: 80/120

    Then fall back to:
    ## Score
    **80/120**

    Finally fall back to the ranked filename.
    """

    score_patterns = [
        r"\*\*TOTAL SCORE:\*\*\s*(\d+)\s*/\s*120",
        r"\*\*TOTAL SCORE:\s*(\d+)\s*/\s*120\*\*",
        r"TOTAL SCORE:\s*(\d+)\s*/\s*120",
    ]

    for pattern in score_patterns:
        match = re.search(
            pattern,
            text,
            flags=re.IGNORECASE
        )

        if match:
            return int(match.group(1))

    match = re.search(
        r"##\s+Score\s+\*\*(\d+)\s*/\s*120\*\*",
        text,
        flags=re.IGNORECASE
    )

    if match:
        return int(match.group(1))

    match = re.search(
        r"##\s+Score\s*\n+\s*\*\*(\d+)\s*/\s*120\*\*",
        text,
        flags=re.IGNORECASE
    )

    if match:
        return int(match.group(1))

    match = re.search(
        r"(?im)^\s*(?:\*\*)?#{1,6}\s*Score(?:\*\*)?\s*$"
        r"\s*(?:\*\*)?(\d+)\s*/\s*120(?:\*\*)?",
        text
    )

    if match:
        return int(match.group(1))

    match = re.search(
        r"_(\d{3})(?:_RESERVE)?$",
        file_path.stem
    )

    if match:
        return int(match.group(1))

    return 0


def extract_video_id(text, file_path):
    match = re.search(
        r"\*\*Video ID:\*\*\s*([A-Za-z0-9_-]+)",
        text,
        flags=re.IGNORECASE
    )

    if match:
        return match.group(1)

    match = re.search(
        r"(?im)^\s*(?:\*\*)?#\s+([A-Za-z0-9_-]+)\s+[—-]",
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

    return None


def extract_title(text, file_path):
    match = re.search(
        r"(?im)^\s*(?:\*\*)?#\s+[A-Za-z0-9_-]+\s+[—-]\s+(.+?)\s*(?:\*\*)?$",
        text,
        flags=re.MULTILINE
    )

    if match:
        return match.group(1).strip()

    match = re.search(
        r"(?im)^\s*(?:\*\*)?Working Title:(?:\*\*)?\s*(.+?)\s*(?:\*\*)?$",
        text,
        flags=re.IGNORECASE
    )

    if match:
        return match.group(1).strip()

    return pretty_name(file_path.stem)


def extract_final_script_section(text):
    """
    Extract completed content beneath:
    # FINAL 60-SECOND SCRIPT

    The original placeholder may remain in the file.
    A script is considered complete when meaningful content
    remains after removing that placeholder/separators.
    """

    match = re.search(
        r"(?im)^\s*(?:\*\*)?#\s*FINAL\s+60[-–— ]SECOND\s+SCRIPT\s*(?:\*\*)?$",
        text
    )

    if not match:
        return None

    section = text[match.end():].strip()

    # Remove placeholder wherever it remains.
    section = re.sub(
        r"(?i)PASTE\s+THE\s+FINAL\s+APPROVED\s+SCRIPT\s+BELOW\s+THIS\s+LINE\.?",
        "",
        section
    ).strip()

    # Remove Markdown separators at the beginning/end.
    section = re.sub(
        r"^\s*(?:---+\s*)+",
        "",
        section
    ).strip()

    section = re.sub(
        r"(?:\s*---+)+\s*$",
        "",
        section
    ).strip()

    # Empty / placeholder-only section.
    if len(section) < 100:
        return None

    return section

def get_finished_video_files(topic_folder):
    """
    Only return individual files that already contain
    a completed final script.
    """

    videos = []

    for file in topic_folder.glob("*.md"):

        text = file.read_text(
            encoding="utf-8"
        )

        final_script = extract_final_script_section(
            text
        )

        if final_script is None:
            continue

        video_id = extract_video_id(
            text,
            file
        )

        if not video_id:
            continue

        score = extract_score(
            text,
            file
        )

        title = extract_title(
            text,
            file
        )

        videos.append(
            {
                "file": file,
                "text": text,
                "final_script": final_script,
                "video_id": video_id,
                "score": score,
                "title": title,
            }
        )

    videos.sort(
        key=lambda item: (
            -item["score"],
            item["video_id"]
        )
    )

    return videos


def find_matching_file(
    base_dir,
    subject_slug,
    topic_number
):
    """
    Find exactly one numbered topic .md file.
    """

    subject_dir = (
        base_dir
        / subject_slug
    )

    if base_dir.name == "01_ncert_summaries":
        subject_dir = (
            subject_dir
            / "md"
        )

    if not subject_dir.exists():
        return None

    prefix = f"{topic_number:03d}_"

    matches = sorted(
        file
        for file in subject_dir.glob("*.md")
        if file.name.startswith(prefix)
    )

    if len(matches) != 1:
        return None

    return matches[0]


# =========================================================
# MAIN
# =========================================================

def main():

    print()
    print("=" * 68)
    print(
        "        UPSC ANCHOR — CREATE STORYBOARD PROMPT"
    )
    print("=" * 68)

    # =====================================================
    # CHECK INSTRUCTIONS
    # =====================================================

    if not STORYBOARD_INSTRUCTIONS.exists():

        print()
        print(
            "ERROR: storyboard_instructions.md not found."
        )

        print()
        print("Expected location:")
        print(
            STORYBOARD_INSTRUCTIONS
        )

        return

    storyboard_instructions = (
        STORYBOARD_INSTRUCTIONS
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
            "ERROR: No subject folders found in:"
        )
        print(
            VIDEO_SCRIPTS_DIR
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
            "ERROR: No individual-video "
            "topic folders found."
        )

        return

    print()
    print(
        f"{subject_name.upper()} TOPICS"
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
    # FINISHED PHASE-1 VIDEOS
    # =====================================================

    videos = get_finished_video_files(
        topic["folder"]
    )

    videos = [
        video
        for video in videos
        if video["score"] >= 80
    ]

    if not videos:

        print()
        print(
            "ERROR: No Phase-1 videos scoring "
            "80/120 or above with completed "
            "final scripts were found."
        )

        return

    print()
    print(
        f"TOPIC {topic['number']:03d} — "
        f"{topic['name']}"
    )

    print()
    print(
        "STORYBOARD QUEUE — COMPLETED FINAL SCRIPTS"
    )
    print("-" * 68)

    for rank, video in enumerate(
        videos,
        start=1
    ):

        print(
            f"{rank:02d}. "
            f"{video['video_id']} | "
            f"{video['score']}/120 | "
            f"{video['title']}"
        )

    try:

        selected_rank = int(
            input(
                "\nEnter video rank "
                "(1 = highest-rated finished script): "
            )
        )

    except ValueError:

        print()
        print(
            "ERROR: Enter a valid rank."
        )

        return

    if not (
        1 <= selected_rank
        <= len(videos)
    ):

        print()
        print(
            f"ERROR: Rank must be between "
            f"1 and {len(videos)}."
        )

        return

    selected_video = (
        videos[
            selected_rank - 1
        ]
    )

    # =====================================================
    # SUPPORTING SOURCES
    # =====================================================

    ncert_file = find_matching_file(
        NCERT_SUMMARIES_DIR,
        subject_slug,
        topic["number"]
    )

    blueprint_file = find_matching_file(
        BLUEPRINTS_DIR,
        subject_slug,
        topic["number"]
    )

    if ncert_file is None:

        print()
        print(
            "ERROR: Matching NCERT summary not found."
        )

        return

    if blueprint_file is None:

        print()
        print(
            "ERROR: Matching blueprint not found."
        )

        return

    ncert_text = (
        ncert_file
        .read_text(
            encoding="utf-8"
        )
        .strip()
    )

    blueprint_text = (
        blueprint_file
        .read_text(
            encoding="utf-8"
        )
        .strip()
    )

    # =====================================================
    # CREATE STORYBOARD PROMPT
    # =====================================================

    STORYBOARD_PROMPTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    prompt_file = (
        STORYBOARD_PROMPTS_DIR
        / (
            f"{selected_rank:02d}_"
            f"{selected_video['video_id']}_"
            f"{selected_video['score']:03d}_"
            f"storyboard_prompt.txt"
        )
    )

    generated_prompt = f"""# UPSC ANCHOR — BOOK-PAGE STORYBOARD GENERATION TASK

SUBJECT: {subject_name}

TOPIC NUMBER: {topic["number"]}

TOPIC: {topic["name"]}

VIDEO ID: {selected_video["video_id"]}

VIDEO TITLE: {selected_video["title"]}

TOTAL SCORE: {selected_video["score"]}/120


============================================================
IMPORTANT — FINAL NARRATION IS LOCKED
============================================================

The final narration below is already approved.

DO NOT rewrite it.
DO NOT paraphrase it.
DO NOT shorten it.
DO NOT add narration.
DO NOT create an alternative script.

Your job is to create ONLY the 4–5 page illustrated-book storyboard.


============================================================
INDIVIDUAL VIDEO FILE
============================================================

SOURCE:
{selected_video["file"]}

{selected_video["text"]}


============================================================
LOCKED FINAL SCRIPT
============================================================

{selected_video["final_script"]}


============================================================
NCERT TOPIC SUMMARY
============================================================

SOURCE:
{ncert_file}

{ncert_text}


============================================================
MASTER KNOWLEDGE BLUEPRINT
============================================================

SOURCE:
{blueprint_file}

{blueprint_text}


============================================================
BOOK-PAGE STORYBOARD INSTRUCTIONS
============================================================

{storyboard_instructions}


============================================================
CURRENT TASK
============================================================

Create ONE production-ready BOOK-PAGE STORYBOARD for:

Video ID: {selected_video["video_id"]}

Working Title: {selected_video["title"]}

Use approximately 4–5 master illustrated pages.

Remember the locked visual direction:

- premium illustrated educational book
- light warm ivory / soft off-white background
- subtle paper texture
- less yellow/sepia than the earlier reference page
- strong educational illustration
- selected script ideas written on-page
- not the full narration
- selective highlighting
- consistent visual language across all pages
- timed zoom/reveal/highlight movements inside each page

Return only the storyboard output required by storyboard_instructions.md.

Do not create image-generation prompts yet.
Do not rewrite the narration.
Do not explain your process.
"""

    prompt_file.write_text(
        generated_prompt,
        encoding="utf-8"
    )

    # =====================================================
    # CREATE STORYBOARD OUTPUT FILE
    # =====================================================

    storyboard_topic_dir = (
        STORYBOARDS_DIR
        / subject_slug
        / f"{topic['number']:03d}_{topic['slug']}"
    )

    storyboard_topic_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    storyboard_output_file = (
        storyboard_topic_dir
        / f"{selected_video['video_id']}_storyboard.md"
    )

    if not storyboard_output_file.exists():

        storyboard_template = f"""# {selected_video["video_id"]} — STORYBOARD

## Subject

**{subject_name}**

## Topic

**{topic["number"]:03d} — {topic["name"]}**

## Video

**{selected_video["video_id"]} — {selected_video["title"]}**

## Score

**{selected_video["score"]}/120**

## Status

**STORYBOARD PENDING**

---

# FINAL STORYBOARD

PASTE THE GENERATED STORYBOARD BELOW THIS LINE.

---
"""

        storyboard_output_file.write_text(
            storyboard_template,
            encoding="utf-8"
        )

        storyboard_file_status = "CREATED"

    else:

        storyboard_file_status = "ALREADY EXISTS"

    # =====================================================
    # RESULT
    # =====================================================

    print()
    print("=" * 68)
    print("READY")
    print("=" * 68)

    print()
    print("Selected Video:")
    print(
        f"{selected_video['video_id']} | "
        f"{selected_video['score']}/120 | "
        f"{selected_video['title']}"
    )

    print()
    print("Individual Video File:")
    print(
        selected_video["file"]
    )

    print()
    print("Storyboard Prompt:")
    print(
        prompt_file
    )

    print()
    print(
        f"Storyboard Output File ({storyboard_file_status}):"
    )
    print(
        storyboard_output_file
    )

    print()
    print("NEXT:")
    print(
        "1. Open the generated prompt inside "
        "temp/storyboard_prompts."
    )
    print(
        "2. Copy the entire prompt into ChatGPT."
    )
    print(
        "3. Paste the returned BOOK-PAGE STORYBOARD into:"
    )
    print(
        storyboard_output_file
    )
    print(
        "4. Save the file before moving to "
        "image-prompt generation."
    )


# =========================================================
# RUN
# =========================================================

if __name__ == "__main__":
    main()