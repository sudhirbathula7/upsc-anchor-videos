from pathlib import Path
import re


# =========================================================
# PATHS
# =========================================================

ROOT = Path(__file__).resolve().parent.parent

VIDEO_SCRIPTS_DIR = ROOT / "03_video_scripts"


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


def parse_topic_filename(file_path):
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

    return {
        "number": int(match.group(1)),
        "slug": match.group(2),
        "name": pretty_name(match.group(2)),
        "file": file_path,
    }


def get_subject_folders():
    if not VIDEO_SCRIPTS_DIR.exists():
        return []

    return sorted(
        folder
        for folder in VIDEO_SCRIPTS_DIR.iterdir()
        if folder.is_dir()
    )


def get_topic_plan_files(subject_folder):
    """
    Read only top-level numbered topic plan files.

    Example:
    03_video_scripts/geography/
    019_structure_and_layers_of_the_earth.md
    """

    topics = []

    for file in subject_folder.glob("*.md"):

        parsed = parse_topic_filename(file)

        if parsed:
            topics.append(parsed)

    return sorted(
        topics,
        key=lambda item: item["number"]
    )


def extract_field(section, label):
    """
    Extract a markdown field such as:

    **Video ID:**
    GEO-EARTH-19-07
    """

    pattern = (
        rf"(?im)^\s*(?:\*\*)?"
        rf"{re.escape(label)}:"
        rf"(?:\*\*)?\s*(?:\n\s*)?(.+?)\s*(?:\*\*)?$"
    )
    match = re.search(
        pattern,
        section,
        flags=re.IGNORECASE
    )

    if not match:
        return None

    value = match.group(1).strip()

    # Remove simple markdown bold markers if present
    value = value.replace("**", "").strip()

    return value


def extract_total_score(section):
    """
    Extract TOTAL SCORE from common content-plan formats.

    Supported examples:

    **TOTAL SCORE:** 80/120
    # **TOTAL SCORE: 80/120**
    ## **TOTAL SCORE: 80/120**
    TOTAL SCORE: 80/120
    """

    patterns = [
        r"\*\*TOTAL SCORE:\*\*\s*(\d+)\s*/\s*120",
        r"\*\*TOTAL SCORE:\s*(\d+)\s*/\s*120\*\*",
        r"TOTAL SCORE:\s*(\d+)\s*/\s*120",
    ]

    for pattern in patterns:
        match = re.search(
            pattern,
            section,
            flags=re.IGNORECASE
        )

        if match:
            return f"{int(match.group(1))}/120"

    return ""


def extract_video_sections(plan_text):
    """
    Extract all sections starting with:

    ## VIDEO 01 — Title

    and ending before the next VIDEO heading or
    the final production-order section.
    """

    heading_pattern = re.compile(
        r"(?im)^\s*(?:\*\*)?#{1,6}\s*VIDEO\s+(\d+)"
        r"(?:\s+[—-]\s+(.+?))?\s*(?:\*\*)?$"
    )

    matches = list(
        heading_pattern.finditer(plan_text)
    )

    videos = []

    for index, match in enumerate(matches):

        start = match.start()

        if index + 1 < len(matches):
            end = matches[index + 1].start()
        else:
            final_heading = re.search(
                r"(?im)^\s*(?:\*\*)?#{1,6}\s*"
                r"(?:\d+\.\s*)?"
                r"(?:PRIORITY-A\s+)?"
                r"(?:PRODUCTION ORDER|RESERVE LIST|COVERAGE CHECK)"
                r"\s*(?:\*\*)?$",
                plan_text[match.end():]
            )

            end = (
                match.end() + final_heading.start()
                if final_heading
                else len(plan_text)
            )

        section = plan_text[start:end].strip()

        video_number = int(match.group(1))

        heading_title = (
            match.group(2).strip()
            if match.group(2)
            else None
        )

        working_title = extract_field(
            section,
            "Working Title"
        )

        if working_title:
            heading_title = working_title

        if not heading_title:
            heading_title = f"Video {video_number:02d}"

        video_id = extract_field(
            section,
            "Video ID"
        )

        decision = extract_field(
            section,
            "Decision"
        )

        total_score = extract_total_score(
            section
        )

        priority = extract_field(
            section,
            "Priority"
        )

        if not video_id:
            # Fallback ID if the content plan omitted one
            video_id = f"VIDEO-{video_number:02d}"

        videos.append(
            {
                "video_number": video_number,
                "title": heading_title,
                "video_id": video_id,
                "decision": (
                    decision.upper()
                    if decision
                    else "UNKNOWN"
                ),
                "total_score": total_score or "",
                "priority": priority or "",
                "section": section,
            }
        )

    return videos



def score_value(video):
    """
    Convert TOTAL SCORE text such as 113/120 into integer 113.
    Missing or unreadable scores return 0.
    """
    score_text = str(video.get("total_score", ""))
    match = re.search(r"(\d+)", score_text)

    if not match:
        return 0

    return int(match.group(1))


def safe_filename(text):
    """
    Keep IDs such as:
    GEO-EARTH-19-07
    """

    cleaned = re.sub(
        r'[<>:"/\\|?*]+',
        "_",
        text
    )

    return cleaned.strip().rstrip(".")


def create_video_file(
    output_folder,
    topic,
    video
):
    """
    Create/maintain one individual video file using ranked naming.

    Filename examples:

    01_GEO-INTERIOR-07_113.md
    09_GEO-INTERIOR-09_074_RESERVE.md

    If an older file for the same Video ID exists, it is safely
    renamed to the current ranked filename instead of duplicated.
    """

    rank = video.get("rank", 0)
    score = score_value(video)

    reserve_suffix = (
        "_RESERVE"
        if score < 80
        else ""
    )

    filename = (
        f"{rank:02d}_"
        f"{safe_filename(video['video_id'])}_"
        f"{score:03d}"
        f"{reserve_suffix}.md"
    )

    output_file = (
        output_folder
        / filename
    )

    content = f"""# {video["video_id"]} — {video["title"]}

## Topic

**{topic["number"]:03d} — {topic["name"]}**

## Production Rank

**{rank:02d}**

## Score

**{score}/120**

## Decision

**{video["decision"]}**

## Status

**CONTENT PLAN APPROVED — FINAL SCRIPT PENDING**

## Content-Plan Source

{video["section"]}

---

# FINAL 60-SECOND SCRIPT

PASTE THE FINAL APPROVED SCRIPT BELOW THIS LINE.

---
"""

    if output_file.exists():
        return (
            output_file,
            "ALREADY EXISTS"
        )

    video_id_safe = safe_filename(
        video["video_id"]
    )

    candidates = []

    for existing in output_folder.glob("*.md"):

        if existing == output_file:
            continue

        if (
            existing.stem == video_id_safe
            or re.match(
                rf"^\d{{2}}_{re.escape(video_id_safe)}_\d{{3}}(?:_RESERVE)?$",
                existing.stem,
                flags=re.IGNORECASE
            )
        ):
            candidates.append(existing)

    if len(candidates) == 1:

        old_file = candidates[0]

        try:
            old_file.rename(
                output_file
            )

            return (
                output_file,
                f"RENAMED FROM {old_file.name}"
            )

        except OSError as exc:

            return (
                old_file,
                f"RENAME FAILED — {exc}"
            )

    if len(candidates) > 1:

        print()
        print(
            f"WARNING: Multiple existing files found "
            f"for {video['video_id']}:"
        )

        for item in candidates:
            print(
                f"- {item.name}"
            )

        print(
            "No file was renamed automatically."
        )

        return (
            output_file,
            "SKIPPED — MULTIPLE EXISTING FILES"
        )

    output_file.write_text(
        content,
        encoding="utf-8"
    )

    return (
        output_file,
        "CREATED"
    )


# =========================================================
# MAIN
# =========================================================

def main():

    print()
    print("=" * 68)
    print("   UPSC ANCHOR — CREATE INDIVIDUAL VIDEO SCRIPT FILES")
    print("=" * 68)

    # =====================================================
    # SUBJECT
    # =====================================================

    subject_folders = get_subject_folders()

    if not subject_folders:

        print()
        print("ERROR: No subject folders found in:")
        print(VIDEO_SCRIPTS_DIR)
        return

    print()
    print("SUBJECTS")
    print("-" * 68)

    for index, folder in enumerate(
        subject_folders,
        start=1
    ):
        print(
            f"{index}. {pretty_name(folder.name)}"
        )

    try:
        subject_choice = int(
            input("\nEnter subject number: ")
        )
    except ValueError:
        print("\nERROR: Enter a valid number.")
        return

    if not (
        1 <= subject_choice <= len(subject_folders)
    ):
        print("\nERROR: Invalid subject number.")
        return

    subject_folder = (
        subject_folders[subject_choice - 1]
    )

    subject_name = pretty_name(
        subject_folder.name
    )

    # =====================================================
    # TOPIC PLAN
    # =====================================================

    topics = get_topic_plan_files(
        subject_folder
    )

    if not topics:

        print()
        print("ERROR: No topic content-plan files found.")
        print()
        print("Expected example:")
        print(
            subject_folder
            / "019_structure_and_layers_of_the_earth.md"
        )
        return

    print()
    print(
        f"{subject_name.upper()} TOPIC CONTENT PLANS"
    )
    print("-" * 68)

    for topic in topics:
        print(
            f"{topic['number']}. "
            f"{topic['name']}"
        )

    try:
        selected_number = int(
            input("\nEnter topic number: ")
        )
    except ValueError:
        print("\nERROR: Enter a valid topic number.")
        return

    topic = next(
        (
            item
            for item in topics
            if item["number"] == selected_number
        ),
        None
    )

    if topic is None:
        print()
        print(
            f"ERROR: Topic {selected_number} "
            "was not found."
        )
        return

    plan_text = topic["file"].read_text(
        encoding="utf-8"
    )

    videos = extract_video_sections(
        plan_text
    )

    # CURRENT PRODUCTION CUTOFF:
    # 80/120 OR ABOVE = PRODUCE
    # BELOW 80/120 = RESERVE
    for video in videos:
        score = score_value(video)
        video["decision"] = "PRODUCE" if score >= 80 else "RESERVE"

    videos.sort(
        key=score_value,
        reverse=True
    )

    for rank, video in enumerate(videos, start=1):
        video["rank"] = rank

    if not videos:
        print()
        print(
            "ERROR: No VIDEO sections could be "
            "parsed from the content plan."
        )
        print()
        print("Expected headings such as:")
        print("## VIDEO 01")
        print("or:")
        print("## VIDEO 01 — Working Title")
        return

    # =====================================================
    # DISPLAY PARSED VIDEOS
    # =====================================================

    print()
    print(
        f"TOPIC {topic['number']:03d} — "
        f"{topic['name']}"
    )
    print("-" * 68)

    produce_videos = []

    reserve_videos = []

    for video in videos:

        score = (
            f" | {video['total_score']}"
            if video["total_score"]
            else ""
        )

        print(
            f"{video['video_number']:02d}. "
            f"{video['video_id']} | "
            f"{video['decision']}{score} | "
            f"{video['title']}"
        )

        if "PRODUCE" in video["decision"]:
            produce_videos.append(video)
        else:
            reserve_videos.append(video)

    # =====================================================
    # CREATION MODE
    # =====================================================

    print()
    print("CREATE")
    print()
    print("1. PRODUCE videos only (80/120 or above)")
    print("2. All videos, including RESERVE (below 80/120)")
    print("3. One selected video only")

    choice = input(
        "\nEnter option: "
    ).strip()

    if choice == "1":

        selected_videos = produce_videos

    elif choice == "2":

        selected_videos = videos

    elif choice == "3":

        requested_id = input(
            "\nEnter Video ID "
            "(example GEO-EARTH-19-07): "
        ).strip().upper()

        selected_video = next(
            (
                item
                for item in videos
                if item["video_id"].upper()
                == requested_id
            ),
            None
        )

        if selected_video is None:
            print()
            print(
                f"ERROR: Video ID "
                f"{requested_id} not found."
            )
            return

        selected_videos = [
            selected_video
        ]

    else:

        print()
        print("ERROR: Invalid option.")
        return

    if not selected_videos:

        print()
        print(
            "ERROR: No videos matched "
            "the selected creation mode."
        )
        return

    # =====================================================
    # OUTPUT FOLDER
    # =====================================================

    topic_folder = (
        subject_folder
        / topic["file"].stem
    )

    topic_folder.mkdir(
        parents=True,
        exist_ok=True
    )

    # =====================================================
    # CREATE FILES
    # =====================================================

    print()
    print("=" * 68)
    print("CREATING VIDEO FILES")
    print("=" * 68)

    created_count = 0

    for video in selected_videos:

        output_file, status = create_video_file(
            topic_folder,
            topic,
            video
        )

        print()
        print(
            f"{video['video_id']} "
            f"— {status}"
        )
        print(output_file)

        if (
            status == "CREATED"
            or status.startswith("RENAMED FROM")
        ):
            created_count += 1

    # =====================================================
    # RESULT
    # =====================================================

    print()
    print("=" * 68)
    print("DONE")
    print("=" * 68)

    print()
    print("Topic folder:")
    print(topic_folder)

    print()
    print(
        f"Selected videos : "
        f"{len(selected_videos)}"
    )

    print(
        f"Files created/renamed: "
        f"{created_count}"
    )

    print()
    print("Example structure:")
    print()
    print(
        f"03_video_scripts/{subject_folder.name}/"
    )
    print(
        f"├── {topic['file'].name}"
    )
    print(
        f"└── {topic['file'].stem}/"
    )

    for video in selected_videos:
        print(
            f"    ├── "
            f"{safe_filename(video['video_id'])}.md"
        )

    print()
    print(
        "Each individual file contains its own "
        "approved content-plan block and a "
        "placeholder for the final 60-second script."
    )


# =========================================================
# RUN
# =========================================================

if __name__ == "__main__":
    main()