from pathlib import Path
import re


# ============================================================
# UPSC ANCHOR — PREPARE IMAGE GENERATION
# ============================================================
#
# Pipeline step:
#
#   05_image_prompts
#          ↓
#   08_generate_images.py
#          ↓
#   06_images
#
# This tool DOES NOT generate images automatically.
#
# It:
#   1. Finds completed image-prompt sets.
#   2. Lets you select subject, topic and video.
#   3. Extracts one prompt per master page.
#   4. Creates the destination folder in 06_images.
#   5. Creates one prompt .txt file per image.
#   6. Uses the naming convention:
#
#          GEO-019-01-01.png
#
#      GEO = subject code
#      019 = topic number
#      01  = video number
#      01  = image/page number
#
#   7. Creates a manifest showing which PNG files are present/missing.
#
# ============================================================


# ============================================================
# PATHS
# ============================================================

ROOT = Path(__file__).resolve().parent.parent

IMAGE_PROMPTS_DIR = ROOT / "05_image_prompts"
IMAGES_DIR = ROOT / "06_images"


# ============================================================
# SUBJECT CODES
# ============================================================

SUBJECT_CODES = {
    "geography": "GEO",
    "history": "HIS",
    "polity": "POL",
    "economy": "ECO",
    "environment": "ENV",
    "science": "SCI",
    "science_and_technology": "SCI",
    "science_technology": "SCI",
    "art_and_culture": "ART",
    "society": "SOC",
    "ethics": "ETH",
    "international_relations": "IR",
    "security": "SEC",
    "governance": "GOV",
}


# ============================================================
# HELPERS
# ============================================================

def pretty_name(text):
    return (
        text
        .replace("_", " ")
        .replace("-", " ")
        .strip()
        .title()
    )


def subject_code(subject_slug):
    """
    Return a stable 2–4 letter code for the subject.

    Known subjects use SUBJECT_CODES.
    Unknown subjects fall back to the first 3 letters.
    """

    normalized = subject_slug.lower().strip()

    if normalized in SUBJECT_CODES:
        return SUBJECT_CODES[normalized]

    cleaned = re.sub(
        r"[^a-zA-Z0-9]",
        "",
        normalized
    ).upper()

    if not cleaned:
        return "SUB"

    return cleaned[:3]


def parse_topic_folder(folder):
    """
    Expected topic folder:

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
    if not IMAGE_PROMPTS_DIR.exists():
        return []

    return sorted(
        folder
        for folder in IMAGE_PROMPTS_DIR.iterdir()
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


def extract_final_image_prompt_set(text):
    """
    Extract completed content beneath:

        # FINAL IMAGE PROMPT SET

    The placeholder may still exist in the file.
    """

    marker = re.search(
        r"(?im)^\s*\*{0,2}\s*#\s*FINAL\s+IMAGE\s+PROMPT\s+SET\s*\*{0,2}\s*$",
        text
    )

    if not marker:
        return None

    section = text[marker.end():].strip()

    section = re.sub(
        r"(?i)PASTE\s+THE\s+GENERATED\s+IMAGE\s+PROMPT\s+SET\s+BELOW\s+THIS\s+LINE\.?",
        "",
        section
    ).strip()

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

    if len(section) < 100:
        return None

    return section


def extract_video_id(text, file_path):
    """
    Try several common locations for the video ID.
    """

    patterns = [
        r"\*\*Video ID:\*\*\s*([A-Za-z0-9_-]+)",
        r"\*\*Video:\*\*\s*([A-Za-z0-9_-]+)",
        r"^\s*\*{0,2}\s*#\s+([A-Za-z0-9_-]+)\s+[—-]\s+IMAGE PROMPTS\s*\*{0,2}\s*$",
    ]

    for pattern in patterns:
        match = re.search(
            pattern,
            text,
            flags=re.IGNORECASE | re.MULTILINE
        )

        if match:
            return match.group(1).strip()

    return file_path.stem.replace(
        "_image_prompts",
        ""
    )


def extract_title(text):
    patterns = [
        r"\*\*Working Title:\*\*\s*(.+)",
        r"Working Title:\s*(.+)",
        r"\*\*Video:\*\*\s*[A-Za-z0-9_-]+\s+[—-]\s+(.+?)\*\*",
    ]

    for pattern in patterns:
        match = re.search(
            pattern,
            text,
            flags=re.IGNORECASE
        )

        if match:
            return match.group(1).strip()

    return "Untitled Video"


def extract_video_number(video_id):
    """
    Preferred IDs:

        GEO-019-01
        GEO-EARTH-019-01

    We use the final numeric component as the video number.

    If no usable number exists, return None.
    """

    parts = re.findall(
        r"\d+",
        video_id
    )

    if not parts:
        return None

    return int(parts[-1])


def split_page_prompts(prompt_set):
    """
    Split a completed image-prompt set into page prompts.

    Supported headings include examples such as:

        ## PAGE 1
        ## PAGE 01
        ## PAGE 1 — TITLE
        ### PAGE 1
        # PAGE 1
        PAGE 1
        PAGE 01 — TITLE
        IMAGE 1
        IMAGE 01

    Returns:

        [
            {
                "page_number": 1,
                "heading": "...",
                "prompt": "..."
            }
        ]
    """

    heading_pattern = re.compile(
        r"(?im)^\s*\*{0,2}\s*(?:#{1,4}\s*)?"
        r"(?:PAGE|IMAGE)\s+0*(\d+)"
        r"(?:\s*[—:-]\s*(.*?))?\s*\*{0,2}\s*$"
    )

    matches = list(
        heading_pattern.finditer(prompt_set)
    )

    pages = []

    for index, match in enumerate(matches):

        start = match.end()

        if index + 1 < len(matches):
            end = matches[index + 1].start()
        else:
            end = len(prompt_set)

        content = prompt_set[start:end].strip()

        # Remove accidental separators surrounding the prompt.
        content = re.sub(
            r"^\s*(?:---+\s*)+",
            "",
            content
        ).strip()

        content = re.sub(
            r"(?:\s*---+)+\s*$",
            "",
            content
        ).strip()

        if not content:
            continue

        pages.append(
            {
                "page_number": int(match.group(1)),
                "heading": (
                    match.group(2).strip()
                    if match.group(2)
                    else ""
                ),
                "prompt": content,
            }
        )

    return pages


def get_completed_prompt_files(topic_folder):
    items = []

    for file in sorted(
        topic_folder.glob("*_image_prompts.md")
    ):

        text = file.read_text(
            encoding="utf-8"
        )

        final_prompt_set = extract_final_image_prompt_set(
            text
        )

        if not final_prompt_set:
            continue

        pages = split_page_prompts(
            final_prompt_set
        )

        if not pages:
            continue

        video_id = extract_video_id(
            text,
            file
        )

        items.append(
            {
                "file": file,
                "text": text,
                "prompt_set": final_prompt_set,
                "video_id": video_id,
                "title": extract_title(text),
                "pages": pages,
            }
        )

    return items


def image_code(
    subject_abbreviation,
    topic_number,
    video_number,
    page_number
):
    return (
        f"{subject_abbreviation}-"
        f"{topic_number:03d}-"
        f"{video_number:02d}-"
        f"{page_number:02d}"
    )


def create_manifest(
    output_folder,
    subject_name,
    topic,
    selected,
    subject_abbreviation,
    video_number
):
    """
    Create/update a simple Markdown manifest showing expected files.
    """

    manifest_file = (
        output_folder / "image_manifest.md"
    )

    lines = [
        f"# {selected['video_id']} — IMAGE MANIFEST",
        "",
        "## Subject",
        "",
        f"**{subject_name}**",
        "",
        "## Topic",
        "",
        f"**{topic['number']:03d} — {topic['name']}**",
        "",
        "## Video",
        "",
        f"**{selected['video_id']} — {selected['title']}**",
        "",
        "## Image Naming",
        "",
        (
            f"**{subject_abbreviation}-"
            f"{topic['number']:03d}-"
            f"{video_number:02d}-XX.png**"
        ),
        "",
        "## Master Images",
        "",
    ]

    for page in selected["pages"]:

        code = image_code(
            subject_abbreviation,
            topic["number"],
            video_number,
            page["page_number"]
        )

        image_file = output_folder / f"{code}.png"

        status = (
            "COMPLETE"
            if image_file.exists()
            else "MISSING"
        )

        heading_suffix = (
            f" — {page['heading']}"
            if page["heading"]
            else ""
        )

        lines.append(
            f"- [{status}] "
            f"`{code}.png`"
            f"{heading_suffix}"
        )

    lines.extend(
        [
            "",
            "## Rule",
            "",
            "Do not rename completed master images outside this convention.",
            "",
        ]
    )

    manifest_file.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )

    return manifest_file


# ============================================================
# MAIN
# ============================================================

def main():

    print()
    print("=" * 72)
    print("       UPSC ANCHOR — PREPARE IMAGE GENERATION")
    print("=" * 72)

    # ========================================================
    # SUBJECT
    # ========================================================

    subject_folders = get_subject_folders()

    if not subject_folders:

        print()
        print("ERROR: No image-prompt subject folders found in:")
        print(IMAGE_PROMPTS_DIR)

        return

    print()
    print("SUBJECTS")
    print("-" * 72)

    for index, folder in enumerate(
        subject_folders,
        start=1
    ):
        print(
            f"{index}. {pretty_name(folder.name)}"
        )

    try:

        subject_choice = int(
            input(
                "\nEnter subject number: "
            )
        )

    except ValueError:

        print()
        print("ERROR: Enter a valid number.")
        return

    if not (
        1 <= subject_choice
        <= len(subject_folders)
    ):

        print()
        print("ERROR: Invalid subject number.")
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

    abbreviation = subject_code(
        subject_slug
    )

    # ========================================================
    # TOPIC
    # ========================================================

    topics = get_topic_folders(
        subject_folder
    )

    if not topics:

        print()
        print("ERROR: No topic folders found in:")
        print(subject_folder)
        return

    print()
    print(
        f"{subject_name.upper()} IMAGE-PROMPT TOPICS"
    )
    print("-" * 72)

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
        print("ERROR: Enter a valid topic number.")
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
            f"ERROR: Topic {selected_number} not found."
        )
        return

    # ========================================================
    # COMPLETED IMAGE PROMPT SETS
    # ========================================================

    prompt_sets = get_completed_prompt_files(
        topic["folder"]
    )

    if not prompt_sets:

        print()
        print(
            "ERROR: No completed image-prompt sets found."
        )
        print()
        print(
            "Paste the generated prompt set beneath "
            "'# FINAL IMAGE PROMPT SET' first."
        )
        return

    print()
    print(
        f"TOPIC {topic['number']:03d} — "
        f"{topic['name']}"
    )

    print()
    print("COMPLETED IMAGE-PROMPT SETS")
    print("-" * 72)

    for index, item in enumerate(
        prompt_sets,
        start=1
    ):

        auto_video_number = extract_video_number(
            item["video_id"]
        )

        video_number_text = (
            f"{auto_video_number:02d}"
            if auto_video_number is not None
            else "?"
        )

        print(
            f"{index:02d}. "
            f"{item['video_id']} | "
            f"video {video_number_text} | "
            f"{len(item['pages'])} pages | "
            f"{item['title']}"
        )

    try:

        prompt_choice = int(
            input(
                "\nEnter image-prompt set number: "
            )
        )

    except ValueError:

        print()
        print("ERROR: Enter a valid number.")
        return

    if not (
        1 <= prompt_choice
        <= len(prompt_sets)
    ):

        print()
        print("ERROR: Invalid selection.")
        return

    selected = (
        prompt_sets[
            prompt_choice - 1
        ]
    )

    # ========================================================
    # VIDEO NUMBER
    # ========================================================

    auto_video_number = extract_video_number(
        selected["video_id"]
    )

    if auto_video_number is not None:

        video_number = auto_video_number

        print()
        print(
            f"Detected video number: "
            f"{video_number:02d}"
        )

    else:

        try:

            video_number = int(
                input(
                    "\nEnter video number "
                    "(example 1 for video 01): "
                )
            )

        except ValueError:

            print()
            print("ERROR: Enter a valid video number.")
            return

    if video_number < 1 or video_number > 99:

        print()
        print(
            "ERROR: Video number must be between 1 and 99."
        )
        return

    # ========================================================
    # OUTPUT DIRECTORY
    # ========================================================

    video_code = (
        f"{abbreviation}-"
        f"{topic['number']:03d}-"
        f"{video_number:02d}"
    )

    output_folder = (
        IMAGES_DIR
        / subject_slug
        / (
            f"{topic['number']:03d}_"
            f"{topic['slug']}"
        )
        / video_code
    )

    output_folder.mkdir(
        parents=True,
        exist_ok=True
    )

    # ========================================================
    # CREATE INDIVIDUAL PROMPT FILES
    # ========================================================

    print()
    print("=" * 72)
    print("PREPARING IMAGE FILES")
    print("=" * 72)

    for page in selected["pages"]:

        code = image_code(
            abbreviation,
            topic["number"],
            video_number,
            page["page_number"]
        )

        prompt_file = (
            output_folder
            / f"{code}_prompt.txt"
        )

        expected_image = (
            output_folder
            / f"{code}.png"
        )

        heading_line = (
            page["heading"]
            if page["heading"]
            else f"Page {page['page_number']:02d}"
        )

        prompt_content = f"""UPSC ANCHOR — MASTER IMAGE

IMAGE CODE: {code}
SUBJECT: {subject_name}
TOPIC: {topic["number"]:03d} — {topic["name"]}
VIDEO ID: {selected["video_id"]}
VIDEO NUMBER: {video_number:02d}
PAGE NUMBER: {page["page_number"]:02d}
PAGE TITLE: {heading_line}

EXPECTED OUTPUT FILENAME:
{code}.png

============================================================
IMAGE GENERATION PROMPT
============================================================

{page["prompt"]}
"""

        prompt_file.write_text(
            prompt_content,
            encoding="utf-8"
        )

        image_status = (
            "IMAGE EXISTS"
            if expected_image.exists()
            else "IMAGE MISSING"
        )

        print()
        print(
            f"{code} | {image_status}"
        )
        print(
            f"Prompt: {prompt_file.name}"
        )

    # ========================================================
    # MANIFEST
    # ========================================================

    manifest_file = create_manifest(
        output_folder,
        subject_name,
        topic,
        selected,
        abbreviation,
        video_number
    )

    # ========================================================
    # RESULT
    # ========================================================

    print()
    print("=" * 72)
    print("READY FOR IMAGE GENERATION")
    print("=" * 72)

    print()
    print("Subject code:")
    print(abbreviation)

    print()
    print("Video code:")
    print(video_code)

    print()
    print("Image folder:")
    print(output_folder)

    print()
    print("Expected image names:")

    for page in selected["pages"]:

        code = image_code(
            abbreviation,
            topic["number"],
            video_number,
            page["page_number"]
        )

        print(
            f"  {code}.png"
        )

    print()
    print("Manifest:")
    print(manifest_file)

    print()
    print("NEXT:")
    print(
        "1. Open each *_prompt.txt file."
    )
    print(
        "2. Generate the corresponding image."
    )
    print(
        "3. Save it in this folder using the exact PNG filename shown."
    )
    print(
        "4. Run this tool again anytime to refresh the manifest."
    )


# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":
    main()