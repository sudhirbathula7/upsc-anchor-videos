from pathlib import Path
import re


ROOT = Path(__file__).resolve().parent.parent

NCERT_SUMMARIES_DIR = ROOT / "01_ncert_summaries"
BLUEPRINTS_DIR = ROOT / "02_blueprints"
TEMP_DIR = ROOT / "temp"
PROMPTS_DIR = ROOT / "prompts"

BLUEPRINT_INSTRUCTIONS = PROMPTS_DIR / "blueprint_instructions.md"


def slugify(text):
    text = text.lower().strip()
    text = text.replace("–", " ")
    text = text.replace("—", " ")
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s-]+", "_", text)
    return text.strip("_")


def get_subjects():
    if not NCERT_SUMMARIES_DIR.exists():
        return []

    return sorted(
        folder
        for folder in NCERT_SUMMARIES_DIR.iterdir()
        if folder.is_dir() and (folder / "md").is_dir()
    )


def extract_topic_from_filename(file_path):
    match = re.match(r"^(\d+)_(.+)\.md$", file_path.name, re.IGNORECASE)

    if not match:
        return None

    topic_number = int(match.group(1))
    text = file_path.read_text(encoding="utf-8")

    topic_name = None

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if line.startswith("# "):
            topic_name = line[2:].strip()
            break

    if not topic_name:
        topic_name = (
            match.group(2)
            .replace("_", " ")
            .replace("-", " ")
            .strip()
            .title()
        )

    return {
        "number": topic_number,
        "name": topic_name,
        "file": file_path,
    }


def get_topics(subject_folder):
    md_dir = subject_folder / "md"
    topics = []

    for file_path in sorted(md_dir.glob("*.md")):
        topic = extract_topic_from_filename(file_path)
        if topic:
            topics.append(topic)

    topics.sort(key=lambda item: item["number"])
    return topics


def has_completed_blueprint(blueprint_file):
    if not blueprint_file.exists():
        return False

    text = blueprint_file.read_text(encoding="utf-8")
    marker = "PASTE THE FINAL GENERATED BLUEPRINT BELOW THIS LINE."

    if marker not in text:
        return len(text.strip()) > 300

    after = text.split(marker, 1)[1]
    after = after.replace("---", "").strip()

    return len(after) > 250


def main():

    print("\n" + "=" * 72)
    print("       UPSC ANCHOR — CREATE NCERT VIDEO BLUEPRINT")
    print("=" * 72)

    if not BLUEPRINT_INSTRUCTIONS.exists():
        print("\nERROR: blueprint_instructions.md not found.")
        print("\nExpected location:")
        print(BLUEPRINT_INSTRUCTIONS)
        return

    instructions = BLUEPRINT_INSTRUCTIONS.read_text(
        encoding="utf-8"
    ).strip()

    subjects = get_subjects()

    if not subjects:
        print("\nERROR: No NCERT subject folders found.")
        print("\nExpected structure:")
        print(NCERT_SUMMARIES_DIR / "geography" / "md")
        return

    print("\nSUBJECTS\n")

    for i, subject_folder in enumerate(subjects, start=1):
        display_name = (
            subject_folder.name
            .replace("_", " ")
            .replace("-", " ")
            .title()
        )
        print(f"{i}. {display_name}")

    try:
        subject_choice = int(input("\nEnter subject number: "))
    except ValueError:
        print("\nERROR: Enter a valid number.")
        return

    if not 1 <= subject_choice <= len(subjects):
        print("\nERROR: Invalid subject number.")
        return

    subject_folder = subjects[subject_choice - 1]
    subject_slug = subject_folder.name
    subject_name = (
        subject_slug
        .replace("_", " ")
        .replace("-", " ")
        .title()
    )

    topics = get_topics(subject_folder)

    if not topics:
        print("\nERROR: No numbered Markdown summaries found in:")
        print(subject_folder / "md")
        return

    print(f"\n{subject_name.upper()} — NCERT MASTER TOPICS")
    print("-" * 72)

    subject_blueprint_dir = BLUEPRINTS_DIR / subject_slug
    md_dir = subject_blueprint_dir / "md"

    for topic in topics:
        topic_slug = slugify(topic["name"])
        blueprint_file = (
            md_dir / f"{topic['number']:03d}_{topic_slug}.md"
        )

        status = "  [DONE]" if has_completed_blueprint(blueprint_file) else ""

        print(
            f"{topic['number']:03d}. "
            f"{topic['name']}"
            f"{status}"
        )

    try:
        selected_number = int(input("\nEnter topic number: "))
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
        print(f"\nERROR: Topic {selected_number} was not found.")
        return

    topic_number = selected_topic["number"]
    topic_name = selected_topic["name"]
    summary_file = selected_topic["file"]

    topic_slug = slugify(topic_name)
    numbered_topic_slug = f"{topic_number:03d}_{topic_slug}"

    summary_text = summary_file.read_text(
        encoding="utf-8"
    ).strip()

    if len(summary_text) < 100:
        print("\nERROR: Selected NCERT summary appears empty.")
        print(summary_file)
        return

    pdf_dir = subject_blueprint_dir / "pdf"

    md_dir.mkdir(parents=True, exist_ok=True)
    pdf_dir.mkdir(parents=True, exist_ok=True)

    blueprint_file = (
        md_dir / f"{numbered_topic_slug}.md"
    )

    if not blueprint_file.exists():
        blueprint_content = f"""# MASTER VIDEO BLUEPRINT

## Subject
{subject_name}

## Topic Number
{topic_number:03d}

## Topic
{topic_name}

## Source Summary
{summary_file.name}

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

    blueprint_prompt_dir = TEMP_DIR / "blueprint_prompts"
    blueprint_prompt_dir.mkdir(parents=True, exist_ok=True)

    prompt_file = (
        blueprint_prompt_dir
        / f"{numbered_topic_slug}_blueprint_prompt.txt"
    )

    generated_prompt = f"""# UPSC ANCHOR — NCERT VIDEO BLUEPRINT TASK

SUBJECT: {subject_name}
TOPIC NUMBER: {topic_number:03d}
TOPIC: {topic_name}

============================================================
ABSOLUTE SOURCE RULE
============================================================

The NCERT MASTER SUMMARY included below controls WHAT may become
a video topic.

Do NOT propose any video whose central idea is not present in
that summary.

Do NOT add a related topic merely because it is useful for UPSC,
commonly taught, interesting, or available online.

Every proposed video must be traceable to concepts explicitly
present in the supplied Markdown summary.

At this BLUEPRINT stage:

- do NOT browse the web;
- do NOT add current affairs;
- do NOT add coaching material;
- do NOT add external examples;
- do NOT expand the topic boundary.

Later script-generation stages may use reliable external/public
sources to improve HOW an approved video topic is explained.

Therefore:

SUMMARY = controls WHAT is taught.
RESEARCH = may later improve HOW it is explained.

The normal aim is approximately 3–5 genuinely distinct videos,
with each eventual video designed for approximately 60–75 seconds.

Do not force a video count.

One video must have one clear core teaching idea.

============================================================
MASTER BLUEPRINT INSTRUCTIONS
============================================================

{instructions}

============================================================
SELECTED AUDITED NCERT MASTER SUMMARY
============================================================

{summary_text}

============================================================
CURRENT TASK
============================================================

Create the MASTER VIDEO BLUEPRINT for:

Subject: {subject_name}
Topic Number: {topic_number:03d}
Topic: {topic_name}

Use ONLY the supplied NCERT master summary to determine the
video topics and their boundaries.

Do not write actual video scripts.

Return only the completed Master Blueprint.
Do not explain your process.
"""

    prompt_file.write_text(
        generated_prompt,
        encoding="utf-8"
    )

    print("\n" + "=" * 72)
    print("READY")
    print("=" * 72)

    print(f"\nSubject       : {subject_name}")
    print(f"Topic Number  : {topic_number:03d}")
    print(f"Topic         : {topic_name}")

    print("\nNCERT Summary:")
    print(summary_file)

    print(f"\nBlueprint [{blueprint_status}]:")
    print(blueprint_file)

    print("\nGenerated Prompt:")
    print(prompt_file)

    print("\nNEXT:")
    print("1. Open the generated prompt in temp/blueprint_prompts.")
    print("2. Copy the entire prompt into ChatGPT.")
    print("3. ChatGPT should return only the Master Video Blueprint.")
    print("4. Paste that output below the marker inside:")
    print(blueprint_file)
    print("5. Save the Markdown file.")
    print("6. Then continue to Step 03.")


if __name__ == "__main__":
    main()
