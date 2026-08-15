from pathlib import Path
import re


# =========================================================
# PATHS
# =========================================================

ROOT = Path(__file__).resolve().parent.parent

SYLLABUS_DIR = ROOT / "syllabus"
BLUEPRINTS_DIR = ROOT / "blueprints"
TEMP_DIR = ROOT / "temp"
PROMPTS_DIR = ROOT / "prompts"

BLUEPRINT_INSTRUCTIONS = PROMPTS_DIR / "blueprint_instructions.md"


# =========================================================
# HELPERS
# =========================================================

def slugify(text):
    """
    Convert a topic name into a clean filename.

    Example:
    Mineral-based Industries
    ->
    mineral_based_industries
    """

    text = text.lower().strip()

    # Replace special dash characters with normal spaces
    text = text.replace("–", " ")
    text = text.replace("—", " ")

    # Remove unwanted characters
    text = re.sub(r"[^\w\s-]", "", text)

    # Convert spaces/hyphens into underscores
    text = re.sub(r"[\s-]+", "_", text)

    return text.strip("_")


def get_subject_files():
    """
    Get all subject .md files from syllabus/
    """

    if not SYLLABUS_DIR.exists():
        return []

    return sorted(SYLLABUS_DIR.glob("*.md"))


def extract_topics(file_path):
    """
    Extract numbered topics from the syllabus file.

    Example syllabus lines:

    293. Agro-based Industries
    294. Mineral-based Industries
    295. Chemical-based Industries

    Returns:

    [
        {
            "number": 293,
            "name": "Agro-based Industries"
        },
        {
            "number": 294,
            "name": "Mineral-based Industries"
        }
    ]

    Headings such as:

    # ECONOMIC GEOGRAPHY
    ## 26. SECONDARY ACTIVITIES

    are ignored.
    """

    topics = []

    text = file_path.read_text(encoding="utf-8")

    for line in text.splitlines():

        line = line.strip()

        # Match ONLY lines beginning directly with:
        # number + period + topic
        #
        # Example:
        # 294. Mineral-based Industries

        match = re.match(r"^(\d+)\.\s+(.+)$", line)

        if match:

            topic_number = int(match.group(1))
            topic_name = match.group(2).strip()

            if topic_name:

                topics.append(
                    {
                        "number": topic_number,
                        "name": topic_name
                    }
                )

    return topics


# =========================================================
# MAIN
# =========================================================

def main():

    print("\n" + "=" * 60)
    print("        UPSC ANCHOR — CREATE BLUEPRINT")
    print("=" * 60)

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

    if (
        subject_choice < 1
        or subject_choice > len(subject_files)
    ):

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
    # EXTRACT TOPICS
    # =====================================================

    topics = extract_topics(subject_file)

    if not topics:

        print(
            f"\nERROR: No numbered topics found in "
            f"{subject_file}"
        )

        print("\nExpected format:")
        print("1. Topic Name")
        print("2. Another Topic")

        return

    # =====================================================
    # DISPLAY TOPICS
    # =====================================================

    print(f"\n{subject_name.upper()} TOPICS")
    print("-" * 60)

    for topic in topics:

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

    # Find topic using ACTUAL syllabus number

    selected_topic = None

    for topic in topics:

        if topic["number"] == selected_number:

            selected_topic = topic
            break

    if selected_topic is None:

        print(
            f"\nERROR: Topic number "
            f"{selected_number} was not found."
        )

        return

    topic_number = selected_topic["number"]
    topic_name = selected_topic["name"]

    topic_slug = slugify(topic_name)

    # Topic number is permanently attached
    # to the repository filename.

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

    subject_blueprint_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    # =====================================================
    # CREATE BLUEPRINT REPOSITORY FILE
    # =====================================================

    blueprint_file = (
        subject_blueprint_dir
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

    blueprint_prompt_dir = TEMP_DIR / "blueprint_prompts"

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


============================================================
BLUEPRINT INSTRUCTIONS
============================================================

{instructions}


============================================================
CURRENT TASK
============================================================

Subject: {subject_name}

Topic Number: {topic_number}

Topic: {topic_name}


Create the complete MASTER KNOWLEDGE BLUEPRINT
for this topic.

The blueprint must follow the Blueprint Instructions above.

Cover the topic completely enough to act as the permanent
knowledge repository for future UPSC Anchor content production.

Do not artificially expand the topic.

Do not create filler simply to increase the amount of content.

Prioritise:

- conceptual clarity
- UPSC relevance
- factual accuracy
- mechanisms and cause-effect relationships
- important comparisons
- misconceptions
- memory opportunities
- visual opportunities
- Prelims usefulness
- Mains usefulness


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

    print("\n" + "=" * 60)
    print("READY")
    print("=" * 60)

    print(f"\nSubject      : {subject_name}")
    print(f"Topic Number : {topic_number}")
    print(f"Topic        : {topic_name}")

    print(
        f"\nBlueprint [{blueprint_status}]:"
    )

    print(blueprint_file)

    print("\nTemporary Prompt:")
    print(prompt_file)

    print("\nNEXT:")

    print(
        "1. Open the generated blueprint prompt "
        "inside temp/blueprint_prompts."
    )

    print(
        "2. Copy the entire prompt into ChatGPT."
    )

    print(
        "3. Generate the master knowledge blueprint."
    )

    print(
        "4. Paste the final output into:"
    )

    print(blueprint_file)


# =========================================================
# RUN
# =========================================================

if __name__ == "__main__":
    main()