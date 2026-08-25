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
FINAL_SCRIPT_INSTRUCTIONS = (
    PROMPTS_DIR / "final_script_instructions.md"
)

TEMP_DIR = ROOT / "temp"
FINAL_SCRIPT_PROMPTS_DIR = (
    TEMP_DIR / "final_script_prompts"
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


def parse_topic_folder(folder):
    """
    Expected folder:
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
            topics.append(
                parsed
            )

    return sorted(
        topics,
        key=lambda item: item["number"]
    )


def parse_score_from_filename(file_path):
    """
    Expected examples:

    01_GEO-INTERIOR-07_110.md
    05_GEO-INTERIOR-08_090_RESERVE.md
    """

    match = re.match(
        r"^(\d+)_([A-Za-z0-9_-]+)_(\d{3})(?:_RESERVE)?$",
        file_path.stem
    )

    if not match:
        return None

    return {
        "rank": int(match.group(1)),
        "video_id": match.group(2),
        "score": int(match.group(3)),
    }


def extract_score_from_content(text):
    patterns = [
        r"(?im)^\s*(?:\*\*)?(?:#{1,6}\s*)?(?:\*\*)?"
        r"TOTAL\s+SCORE:\s*(?:\*\*)?(\d+)\s*/\s*120(?:\*\*)?\s*$",
        r"(?im)^\s*(?:\*\*)?#{1,6}\s*Score(?:\*\*)?\s*$"
        r"\s*(?:\*\*)?(\d+)\s*/\s*120(?:\*\*)?",
    ]

    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE | re.MULTILINE)
        if match:
            return int(match.group(1))

    return 0



def extract_rank_from_content(text):
    match = re.search(
        r"(?im)^\s*(?:\*\*)?#{1,6}\s*Production\s+Rank(?:\*\*)?\s*$"
        r"\s*(?:\*\*)?(\d+)(?:\*\*)?",
        text
    )

    if match:
        return int(match.group(1))

    return 999



def extract_video_id(text):
    match = re.search(
        r"(?im)^\s*(?:\*\*)?Video\s+ID:(?:\*\*)?\s*"
        r"([A-Za-z0-9_-]+)\s*(?:\*\*)?$",
        text
    )

    if match:
        return match.group(1)

    heading = re.search(
        r"(?im)^\s*(?:\*\*)?#\s+([A-Za-z0-9_-]+)\s+[—-]",
        text
    )

    if heading:
        return heading.group(1)

    return None



def extract_title(text, fallback_name):
    match = re.search(
        r"(?im)^\s*(?:\*\*)?#\s+[A-Za-z0-9_-]+\s+[—-]\s+"
        r"(.+?)\s*(?:\*\*)?$",
        text
    )

    if match:
        return match.group(1).strip().replace("**", "").strip()

    match = re.search(
        r"(?im)^\s*(?:\*\*)?Working\s+Title:(?:\*\*)?\s*(.+?)"
        r"\s*(?:\*\*)?$",
        text
    )

    if match:
        return match.group(1).strip().replace("**", "").strip()

    return fallback_name



def get_video_files(topic_folder):
    videos = []

    for file in topic_folder.glob("*.md"):

        text = file.read_text(
            encoding="utf-8"
        )

        filename_data = (
            parse_score_from_filename(
                file
            )
        )

        score = (
            filename_data["score"]
            if filename_data
            else extract_score_from_content(
                text
            )
        )

        rank = (
            filename_data["rank"]
            if filename_data
            else extract_rank_from_content(
                text
            )
        )

        video_id = (
            filename_data["video_id"]
            if filename_data
            else extract_video_id(
                text
            )
        )

        if not video_id:
            continue

        title = extract_title(
            text,
            file.stem
        )

        videos.append(
            {
                "file": file,
                "text": text,
                "rank": rank,
                "score": score,
                "video_id": video_id,
                "title": title,
            }
        )

    videos.sort(
        key=lambda item: (
            -item["score"],
            item["rank"],
            item["video_id"]
        )
    )

    # Reassign visible rank based on current score order.
    for index, video in enumerate(
        videos,
        start=1
    ):
        video["display_rank"] = index

    return videos


def find_matching_file(
    base_dir,
    subject_slug,
    topic_number
):
    """
    Find a numbered topic file inside:
    <base>/<subject>/...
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
        for file in subject_dir.glob(
            "*.md"
        )
        if file.name.startswith(
            prefix
        )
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
        "      UPSC ANCHOR — CREATE FINAL SCRIPT PROMPT"
    )
    print("=" * 68)

    # =====================================================
    # CHECK INSTRUCTIONS
    # =====================================================

    if not FINAL_SCRIPT_INSTRUCTIONS.exists():

        print()
        print(
            "ERROR: final_script_instructions.md "
            "not found."
        )

        print()
        print("Expected location:")
        print(
            FINAL_SCRIPT_INSTRUCTIONS
        )

        return

    final_instructions = (
        FINAL_SCRIPT_INSTRUCTIONS
        .read_text(
            encoding="utf-8"
        )
        .strip()
    )

    # =====================================================
    # SUBJECT
    # =====================================================

    subject_folders = (
        get_subject_folders()
    )

    if not subject_folders:

        print()
        print(
            "ERROR: No subject folders found."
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

    subject_slug = (
        subject_folder.name
    )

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
    # VIDEOS
    # =====================================================

    videos = get_video_files(
        topic["folder"]
    )

    # Phase 1 only: 80+
    eligible = [
        video
        for video in videos
        if video["score"] >= 80
    ]

    if not eligible:

        print()
        print(
            "ERROR: No Phase-1 videos "
            "scoring 80/120 or above."
        )

        return

    print()
    print(
        f"TOPIC {topic['number']:03d} — "
        f"{topic['name']}"
    )
    print()
    print(
        "PHASE 1 — FINAL SCRIPT QUEUE "
        "(80/120 OR ABOVE)"
    )
    print("-" * 68)

    for index, video in enumerate(
        eligible,
        start=1
    ):

        print(
            f"{index:02d}. "
            f"{video['video_id']} | "
            f"{video['score']}/120 | "
            f"{video['title']}"
        )

    try:

        selected_rank = int(
            input(
                "\nEnter video rank "
                "(1 = highest-rated): "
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
        <= len(eligible)
    ):

        print()
        print(
            f"ERROR: Rank must be between "
            f"1 and {len(eligible)}."
        )

        return

    selected_video = (
        eligible[
            selected_rank - 1
        ]
    )

    # =====================================================
    # SOURCE FILES
    # =====================================================

    ncert_file = find_matching_file(
        NCERT_SUMMARIES_DIR,
        subject_slug,
        topic["number"]
    )

    blueprint_file = (
        find_matching_file(
            BLUEPRINTS_DIR,
            subject_slug,
            topic["number"]
        )
    )

    if ncert_file is None:

        print()
        print(
            "ERROR: Matching NCERT summary "
            "could not be found."
        )

        return

    if blueprint_file is None:

        print()
        print(
            "ERROR: Matching blueprint "
            "could not be found."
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

    individual_text = (
        selected_video["text"]
        .strip()
    )

    # =====================================================
    # CREATE PROMPT
    # =====================================================

    FINAL_SCRIPT_PROMPTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    prompt_file = (
        FINAL_SCRIPT_PROMPTS_DIR
        / (
            f"{selected_rank:02d}_"
            f"{selected_video['video_id']}_"
            f"{selected_video['score']:03d}_"
            f"final_script_prompt.txt"
        )
    )

    generated_prompt = f"""# UPSC ANCHOR — FINAL SCRIPT GENERATION TASK

SUBJECT: {subject_name}

TOPIC NUMBER: {topic["number"]}

TOPIC: {topic["name"]}

SELECTED VIDEO RANK: {selected_rank}

VIDEO ID: {selected_video["video_id"]}

VIDEO TITLE: {selected_video["title"]}

TOTAL SCORE: {selected_video["score"]}/120


============================================================
IMPORTANT — THIS VIDEO IS ALREADY SELECTED
============================================================

Do not propose alternative videos.

Do not create a new content plan.

Do not re-score the video.

Do not ask for another topic.

Create the final 60-second narration for THIS selected video only.


============================================================
APPROVED INDIVIDUAL VIDEO FILE
============================================================

SOURCE:
{selected_video["file"]}

{individual_text}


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
FINAL SCRIPT INSTRUCTIONS
============================================================

{final_instructions}


============================================================
CURRENT TASK
============================================================

Create ONE polished final 60-second script for:

Video ID: {selected_video["video_id"]}

Working Title: {selected_video["title"]}

The approved individual video content-plan controls the scope.

Return only the output required by the Final Script Instructions.

Do not explain your process.

Do not write storyboard directions yet.

Do not write visual-generation prompts yet.
"""

    prompt_file.write_text(
        generated_prompt,
        encoding="utf-8"
    )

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
    print("NCERT Summary:")
    print(
        ncert_file
    )

    print()
    print("Blueprint:")
    print(
        blueprint_file
    )

    print()
    print("Final Script Prompt:")
    print(
        prompt_file
    )

    print()
    print("NEXT:")
    print(
        "1. Open the generated final-script prompt."
    )
    print(
        "2. Copy the entire prompt into ChatGPT."
    )
    print(
        "3. Copy the returned FINAL 60-SECOND SCRIPT "
        "into the selected individual video file."
    )
    print(
        "4. Replace the placeholder beneath "
        "'# FINAL 60-SECOND SCRIPT'."
    )


# =========================================================
# RUN
# =========================================================

if __name__ == "__main__":
    main()