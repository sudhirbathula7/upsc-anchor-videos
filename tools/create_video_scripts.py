from pathlib import Path
import re


# =========================================================
# PATHS
# =========================================================

ROOT = Path(__file__).resolve().parent.parent

BLUEPRINTS_DIR = ROOT / "blueprints"
NCERT_SUMMARIES_DIR = ROOT / "ncert_summaries"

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

    for file in subject_folder.glob("*.md"):
        parsed = parse_blueprint_filename(file)

        if parsed:
            blueprints.append(parsed)

    blueprints.sort(
        key=lambda item: item["number"]
    )

    return blueprints


def find_ncert_summary(subject_slug, topic_number):
    """
    Find matching NCERT summary by topic number.

    Expected structure:
    ncert_summaries/<subject>/md/019_*.md
    """

    subject_ncert_dir = (
        NCERT_SUMMARIES_DIR
        / subject_slug
        / "md"
    )

    if not subject_ncert_dir.exists():
        print("\nERROR: NCERT summary folder not found.")
        print("\nExpected location:")
        print(subject_ncert_dir)
        return None

    prefix = f"{topic_number:03d}_"

    matches = sorted(
        file
        for file in subject_ncert_dir.glob("*.md")
        if file.name.startswith(prefix)
    )

    if not matches:
        print(
            f"\nERROR: No NCERT summary found for "
            f"Topic {topic_number:03d}."
        )
        print("\nExpected a file beginning with:")
        print(f"{prefix}*.md")
        print("\nInside:")
        print(subject_ncert_dir)
        return None

    if len(matches) > 1:
        print(
            f"\nERROR: Multiple NCERT summaries found for "
            f"Topic {topic_number:03d}:"
        )

        for file in matches:
            print(f"- {file.name}")

        print(
            "\nKeep only one numbered NCERT summary "
            "for this topic."
        )
        return None

    return matches[0]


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
        print("\nERROR: blueprints folder not found.")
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
        print("\nExpected filename example:")
        print("019_structure_and_layers_of_the_earth.md")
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

    if (
        "PASTE THE FINAL GENERATED BLUEPRINT BELOW THIS LINE"
        in blueprint_text
        and len(blueprint_text.splitlines()) < 30
    ):
        print("\nERROR:")
        print("This blueprint has not been filled yet.")
        print("\nBlueprint:")
        print(blueprint_file)
        return

    # =====================================================
    # FIND + READ NCERT SUMMARY
    # =====================================================

    ncert_summary_file = find_ncert_summary(
        subject_slug,
        topic_number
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

    prompt_file = (
        VIDEO_SCRIPT_PROMPTS_DIR
        / f"{numbered_topic_slug}_video_scripts_prompt.txt"
    )

    generated_prompt = f"""# UPSC ANCHOR — VIDEO CONTENT PLAN TASK

SUBJECT: {subject_name}

TOPIC NUMBER: {topic_number}

TOPIC: {topic_name}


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
VIDEO DEPTH RULE
============================================================

Small or overlapping topic:
Combine into 1 video where appropriate.

Normal concept:
1–2 videos.

Large/core concept:
3–4 videos.

Very large/high-value concept:
Up to 5–6 videos only when genuinely necessary.

Do not create filler.

Do not split one concept into multiple videos unless the split
materially improves understanding.

Each proposed video must have a distinct learning purpose.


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

    print("\nBlueprint:")
    print(blueprint_file)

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
        "4. Select a PRODUCE video before generating "
        "the final 60-second narration."
    )


# =========================================================
# RUN
# =========================================================

if __name__ == "__main__":
    main()