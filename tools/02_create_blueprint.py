from pathlib import Path
import re


# =========================================================
# PATHS
# =========================================================

ROOT = Path(__file__).resolve().parent.parent

SYLLABUS_DIR = ROOT / "syllabus"
BLUEPRINTS_DIR = ROOT / "02_blueprints"
TEMP_DIR = ROOT / "temp"
PROMPTS_DIR = ROOT / "prompts"

BLUEPRINT_INSTRUCTIONS = PROMPTS_DIR / "blueprint_instructions.md"


# =========================================================
# PRODUCTION PROFILES
# =========================================================

PRODUCTION_PROFILES = {
    "SERIES": {
        "target": 3000,
        "min_words": 2700,
        "max_words": 3300,
        "purpose": (
            "A substantial topic capable of supporting multiple "
            "genuinely distinct UPSC short videos."
        ),
        "depth_rule": (
            "Develop the topic comprehensively enough to support "
            "multiple independent video questions, but do not repeat "
            "the same concept across sections."
        ),
    },
    "SINGLE": {
        "target": 1500,
        "min_words": 1350,
        "max_words": 1650,
        "purpose": (
            "A focused topic intended to become one strong standalone "
            "UPSC short video."
        ),
        "depth_rule": (
            "Cover only what is needed to understand and produce one "
            "excellent video. Do not create artificial subtopics merely "
            "to increase depth or length."
        ),
    },
    "MERGE": {
        "target": 1000,
        "min_words": 900,
        "max_words": 1100,
        "purpose": (
            "A useful concept that will normally be taught inside a "
            "stronger related topic or series."
        ),
        "depth_rule": (
            "Preserve the concept's essential UPSC value and its likely "
            "linkages, but do not expand it as though it were an "
            "independent full video topic."
        ),
    },
    "BUNDLE": {
        "target": 500,
        "min_words": 450,
        "max_words": 550,
        "purpose": (
            "A small syllabus-useful concept intended for a coherent "
            "miscellaneous/revision bundle."
        ),
        "depth_rule": (
            "Be extremely concise. Capture only the indispensable "
            "concept, exam facts, traps and visual cue. Do not pull in "
            "extra background, examples or tangential material merely "
            "to fill words."
        ),
    },
    "STANDARD": {
        "target": 1500,
        "min_words": 1350,
        "max_words": 1650,
        "purpose": (
            "A topic from a syllabus file that does not yet contain "
            "production-category headings."
        ),
        "depth_rule": (
            "Use a compact standard blueprint until this subject receives "
            "its own production architecture."
        ),
    },
}


# =========================================================
# HELPERS
# =========================================================

def slugify(text):
    """
    Convert a topic name into a clean filename.
    """

    text = text.lower().strip()
    text = text.replace("–", " ")
    text = text.replace("—", " ")
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s-]+", "_", text)

    return text.strip("_")


def get_subject_files():
    """
    Get all subject .md files from syllabus/.
    """

    if not SYLLABUS_DIR.exists():
        return []

    return sorted(SYLLABUS_DIR.glob("*.md"))


def detect_production_heading(line):
    """
    Detect production architecture headings such as:

    # SERIES — MULTI-VIDEO TOPICS
    # SINGLE — ONE-VIDEO TOPICS
    # MERGE — COVER INSIDE RELATED TOPICS
    # BUNDLE — MISCELLANEOUS / REVISION VIDEOS
    """

    cleaned = line.strip().upper()

    if cleaned.startswith("# SERIES"):
        return "SERIES"

    if cleaned.startswith("# SINGLE"):
        return "SINGLE"

    if cleaned.startswith("# MERGE"):
        return "MERGE"

    if cleaned.startswith("# BUNDLE"):
        return "BUNDLE"

    return None


def extract_topics(file_path):
    """
    Extract numbered topics and automatically attach the production
    category defined by the most recent architecture heading.

    Example:

    # SERIES — MULTI-VIDEO TOPICS
    1. Plate Tectonics

    # SINGLE — ONE-VIDEO TOPICS
    94. Earth's Magnetic Field and Geodynamo

    Returns:

    [
        {
            "number": 1,
            "name": "Plate Tectonics",
            "production_type": "SERIES"
        },
        ...
    ]

    For older subject files without production headings, topics receive
    production_type = STANDARD.
    """

    topics = []
    current_type = "STANDARD"

    text = file_path.read_text(encoding="utf-8")

    for raw_line in text.splitlines():

        line = raw_line.strip()

        detected_type = detect_production_heading(line)

        if detected_type:
            current_type = detected_type
            continue

        match = re.match(r"^(\d+)\.\s+(.+)$", line)

        if not match:
            continue

        topic_number = int(match.group(1))
        topic_name = match.group(2).strip()

        if not topic_name:
            continue

        topics.append(
            {
                "number": topic_number,
                "name": topic_name,
                "production_type": current_type,
            }
        )

    return topics


def profile_for(production_type):
    """
    Return the blueprint length/depth profile for the topic.
    """

    return PRODUCTION_PROFILES.get(
        production_type,
        PRODUCTION_PROFILES["STANDARD"]
    )


# =========================================================
# MAIN
# =========================================================

def main():

    print("\n" + "=" * 68)
    print("        UPSC ANCHOR — CREATE ADAPTIVE BLUEPRINT")
    print("=" * 68)

    # =====================================================
    # SUBJECT SELECTION
    # =====================================================

    subject_files = get_subject_files()

    if not subject_files:

        print("\nERROR: No subject files found in:")
        print(SYLLABUS_DIR)
        return

    print("\nSUBJECTS\n")

    for i, file in enumerate(subject_files, start=1):

        subject_display_name = (
            file.stem
            .replace("_", " ")
            .replace("-", " ")
            .title()
        )

        print(f"{i}. {subject_display_name}")

    try:

        subject_choice = int(
            input("\nEnter subject number: ")
        )

    except ValueError:

        print("\nERROR: Enter a valid number.")
        return

    if not 1 <= subject_choice <= len(subject_files):

        print("\nERROR: Invalid subject number.")
        return

    subject_file = subject_files[subject_choice - 1]

    subject_name = (
        subject_file.stem
        .replace("_", " ")
        .replace("-", " ")
        .title()
    )

    subject_slug = slugify(subject_name)

    # =====================================================
    # EXTRACT TOPICS + PRODUCTION TYPE
    # =====================================================

    topics = extract_topics(subject_file)

    if not topics:

        print(
            f"\nERROR: No numbered topics found in "
            f"{subject_file}"
        )

        print("\nExpected format:")
        print("# SERIES — MULTI-VIDEO TOPICS")
        print("1. Topic Name")
        print()
        print("# SINGLE — ONE-VIDEO TOPICS")
        print("2. Another Topic")

        return

    # =====================================================
    # DISPLAY TOPICS
    # =====================================================

    print(f"\n{subject_name.upper()} TOPICS")
    print("-" * 68)

    last_type = None

    for topic in topics:

        if topic["production_type"] != last_type:

            print()
            print(
                f"[{topic['production_type']}]"
            )

            last_type = topic["production_type"]

        print(
            f"{topic['number']}. "
            f"{topic['name']}"
        )

    # =====================================================
    # TOPIC SELECTION
    # =====================================================

    try:

        selected_number = int(
            input("\nEnter topic number: ")
        )

    except ValueError:

        print("\nERROR: Enter a valid number.")
        return

    selected_topic = next(
        (
            topic
            for topic in topics
            if topic["number"] == selected_number
        ),
        None
    )

    if selected_topic is None:

        print(
            f"\nERROR: Topic number "
            f"{selected_number} was not found."
        )

        return

    topic_number = selected_topic["number"]
    topic_name = selected_topic["name"]
    production_type = selected_topic["production_type"]

    profile = profile_for(production_type)

    topic_slug = slugify(topic_name)

    numbered_topic_slug = (
        f"{topic_number:03d}_{topic_slug}"
    )

    # =====================================================
    # CHECK BLUEPRINT INSTRUCTIONS
    # =====================================================

    if not BLUEPRINT_INSTRUCTIONS.exists():

        print("\nERROR: Blueprint instructions not found.")
        print("\nExpected location:")
        print(BLUEPRINT_INSTRUCTIONS)
        return

    instructions = BLUEPRINT_INSTRUCTIONS.read_text(
        encoding="utf-8"
    )

    # =====================================================
    # CREATE BLUEPRINT DIRECTORY
    # =====================================================

    subject_blueprint_dir = (
        BLUEPRINTS_DIR / subject_slug
    )

    md_dir = (
        subject_blueprint_dir / "md"
    )

    pdf_dir = (
        subject_blueprint_dir / "pdf"
    )

    md_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    pdf_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    # =====================================================
    # CREATE BLUEPRINT REPOSITORY FILE
    # =====================================================

    blueprint_file = (
        md_dir
        / f"{numbered_topic_slug}.md"
    )

    if not blueprint_file.exists():

        blueprint_content = f"""# MASTER KNOWLEDGE BLUEPRINT

## Subject
{subject_name}

## Topic Number
{topic_number}

## Topic
{topic_name}

## Production Type
{production_type}

## Blueprint Length
Target: approximately {profile["target"]} words
Flexible range: approximately {profile["min_words"]}–{profile["max_words"]} words

---

PASTE THE FINAL GENERATED BLUEPRINT BELOW THIS LINE.

---

"""

        blueprint_file.write_text(
            blueprint_content,
            encoding="utf-8"
        )

        blueprint_status = "CREATED"

    else:

        blueprint_status = "ALREADY EXISTS"

    # =====================================================
    # CREATE TEMP DIRECTORY
    # =====================================================

    blueprint_prompt_dir = (
        TEMP_DIR / "blueprint_prompts"
    )

    blueprint_prompt_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    # =====================================================
    # CREATE TEMP BLUEPRINT PROMPT
    # =====================================================

    prompt_file = (
        blueprint_prompt_dir
        / f"{numbered_topic_slug}_blueprint_prompt.txt"
    )

    generated_prompt = f"""# UPSC ANCHOR — BLUEPRINT GENERATION TASK

SUBJECT: {subject_name}
TOPIC NUMBER: {topic_number}
TOPIC: {topic_name}

PRODUCTION TYPE: {production_type}

BLUEPRINT TARGET: approximately {profile["target"]} words
FLEXIBLE RANGE: approximately {profile["min_words"]}–{profile["max_words"]} words

PRODUCTION PURPOSE:
{profile["purpose"]}

DEPTH RULE:
{profile["depth_rule"]}


============================================================
MASTER BLUEPRINT INSTRUCTIONS
============================================================

{instructions}


============================================================
CURRENT TASK — CATEGORY-SPECIFIC RULES
============================================================

Create the MASTER KNOWLEDGE BLUEPRINT for:

Subject: {subject_name}
Topic Number: {topic_number}
Topic: {topic_name}
Production Type: {production_type}

TARGET LENGTH:
Approximately {profile["target"]} words.

FLEXIBLE RANGE:
Approximately {profile["min_words"]}–{profile["max_words"]} words.

The range is a guide, not a padding requirement.

If the topic is completely and accurately covered in fewer words,
STOP EARLY.

Never add:
- filler;
- repetition;
- ornamental explanation;
- unnecessary examples;
- loosely related facts;
- artificial subtopics

merely to approach the target word count.

For BUNDLE topics especially:
- stay extremely compact;
- do not turn a minor concept into a mini textbook chapter;
- include only material that will genuinely help a short bundled video;
- generating extra text is considered a failure, not added value.

For MERGE topics:
- preserve enough knowledge to merge the concept correctly into a
  stronger related topic later;
- do not artificially expand it into an independent series.

For SINGLE topics:
- include enough knowledge for one excellent standalone short;
- do not manufacture multiple video angles.

For SERIES topics:
- include sufficient breadth and depth for multiple genuinely distinct
  short-video questions;
- each major idea should still be explained only once.

NON-REPETITION:
Every concept must have one primary home.
Later sections may reference it briefly only when adding NEW UPSC,
current-affairs, visual, memory or exam utility.

Return only the final blueprint.
Do not explain your process.
"""

    prompt_file.write_text(
        generated_prompt,
        encoding="utf-8"
    )

    # =====================================================
    # RESULT
    # =====================================================

    print("\n" + "=" * 68)
    print("READY")
    print("=" * 68)

    print(f"\nSubject         : {subject_name}")
    print(f"Topic Number    : {topic_number}")
    print(f"Topic           : {topic_name}")
    print(f"Production Type : {production_type}")

    print(
        f"Blueprint Target: ~{profile['target']} words "
        f"({profile['min_words']}–{profile['max_words']})"
    )

    print(
        f"\nBlueprint [{blueprint_status}]:"
    )
    print(blueprint_file)

    print("\nTemporary Prompt:")
    print(prompt_file)

    print("\nNEXT:")
    print(
        "1. Open the generated prompt inside "
        "temp/blueprint_prompts."
    )
    print(
        "2. Copy the entire prompt into ChatGPT."
    )
    print(
        "3. Generate the adaptive master knowledge blueprint."
    )
    print(
        "4. Paste the final output into:"
    )
    print(blueprint_file)
    print(
        "5. Save the completed Markdown file."
    )
    print(
        "6. Step 03 will verify this Markdown, create/update "
        "the matching blueprint PDF, and then create the "
        "video content-plan prompt."
    )


# =========================================================
# RUN
# =========================================================

if __name__ == "__main__":
    main()