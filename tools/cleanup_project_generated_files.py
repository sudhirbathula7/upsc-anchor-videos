from pathlib import Path
import shutil
import sys


# ============================================================
# UPSC ANCHOR — SAFE GENERATED-FILES CLEANUP
# ============================================================
#
# PURPOSE
# -------
# Clear old generated project outputs after the Geography
# production syllabus / numbering architecture was redesigned.
#
# THIS SCRIPT KEEPS:
#
#   .venv
#   01_ncert_summaries
#   12_universal_library
#   prompts
#   syllabus
#   templates
#   tools
#
# THIS SCRIPT CLEARS THE CONTENTS OF:
#
#   02_blueprints
#   03_video_scripts
#   04_storyboards
#   05_image_prompts
#   06_images
#   07_motion_plans
#   08_voiceovers
#   09_video_projects
#   10_exports
#   11_tracker
#   cache
#   logs
#   temp
#
# IMPORTANT
# ---------
# The top-level folders themselves are NOT deleted.
# Only their contents are removed.
#
# ============================================================


def find_project_root():
    here = Path(__file__).resolve().parent

    # Script placed directly in project root
    if (
        (here / "01_ncert_summaries").exists()
        and (here / "tools").exists()
    ):
        return here

    # Script placed inside tools/
    if here.name.lower() == "tools":
        parent = here.parent

        if (
            (parent / "01_ncert_summaries").exists()
            and (parent / "tools").exists()
        ):
            return parent

    print()
    print("ERROR: Could not identify the UPSC Anchor project root.")
    print()
    print("Place this file either:")
    print("  1. in the project root, or")
    print("  2. inside the tools folder.")
    sys.exit(1)


ROOT = find_project_root()


CLEAR_FOLDERS = [
    "02_blueprints",
    "03_video_scripts",
    "04_storyboards",
    "05_image_prompts",
    "06_images",
    "07_motion_plans",
    "08_voiceovers",
    "09_video_projects",
    "10_exports",
    "11_tracker",
    "cache",
    "logs",
    "temp",
]


PRESERVE_FOLDERS = [
    ".venv",
    "01_ncert_summaries",
    "12_universal_library",
    "prompts",
    "syllabus",
    "templates",
    "tools",
]


def count_contents(folder):
    if not folder.exists() or not folder.is_dir():
        return 0, 0

    files = 0
    directories = 0

    for item in folder.rglob("*"):
        if item.is_file():
            files += 1
        elif item.is_dir():
            directories += 1

    return files, directories


def clear_folder(folder):
    """
    Delete everything inside folder while preserving folder itself.
    """

    if not folder.exists():
        folder.mkdir(
            parents=True,
            exist_ok=True
        )
        return 0

    removed = 0

    for item in list(folder.iterdir()):

        if item.is_dir():
            shutil.rmtree(item)
        else:
            item.unlink()

        removed += 1

    return removed


def main():

    print()
    print("=" * 72)
    print("      UPSC ANCHOR — SAFE GENERATED-FILES CLEANUP")
    print("=" * 72)

    print()
    print("Project root:")
    print(ROOT)

    # --------------------------------------------------------
    # PRESERVED AREAS
    # --------------------------------------------------------

    print()
    print("THESE FOLDERS WILL BE PRESERVED:")
    print("-" * 72)

    for name in PRESERVE_FOLDERS:
        path = ROOT / name

        status = (
            "FOUND"
            if path.exists()
            else "NOT FOUND"
        )

        print(
            f"  {name:<28} [{status}]"
        )

    # --------------------------------------------------------
    # CLEANUP PREVIEW
    # --------------------------------------------------------

    print()
    print("THE CONTENTS OF THESE FOLDERS WILL BE DELETED:")
    print("-" * 72)

    total_files = 0
    total_dirs = 0

    for name in CLEAR_FOLDERS:

        path = ROOT / name

        if not path.exists():

            print(
                f"  {name:<28} "
                f"[NOT FOUND — WILL CREATE EMPTY]"
            )

            continue

        files, dirs = count_contents(
            path
        )

        total_files += files
        total_dirs += dirs

        print(
            f"  {name:<28} "
            f"[{files} files, {dirs} folders]"
        )

    print()
    print("SUMMARY:")
    print(
        f"  Files scheduled for deletion : {total_files}"
    )
    print(
        f"  Subfolders scheduled         : {total_dirs}"
    )

    # --------------------------------------------------------
    # SAFETY WARNING
    # --------------------------------------------------------

    print()
    print("=" * 72)
    print("WARNING")
    print("=" * 72)

    print()
    print(
        "This permanently removes generated project outputs, "
        "including old Topic 19 / Topic 27 files, old blueprints, "
        "scripts, storyboards, image prompts, generated images, "
        "motion plans, voiceovers, exports, cache, logs and temp files."
    )

    print()
    print(
        "NCERT summaries, syllabus files, prompts, tools, templates, "
        "the virtual environment and universal library are NOT touched."
    )

    confirmation = input(
        '\nType CLEAN GENERATED FILES to continue: '
    ).strip()

    if confirmation != "CLEAN GENERATED FILES":

        print()
        print("Cancelled. Nothing was deleted.")
        return

    # --------------------------------------------------------
    # CLEAN
    # --------------------------------------------------------

    print()
    print("Cleaning generated folders...")
    print("-" * 72)

    for name in CLEAR_FOLDERS:

        path = ROOT / name

        clear_folder(path)

        print(
            f"  CLEARED: {name}"
        )

    # --------------------------------------------------------
    # VERIFY
    # --------------------------------------------------------

    print()
    print("=" * 72)
    print("CLEANUP COMPLETE")
    print("=" * 72)

    print()
    print("Verification:")

    all_clear = True

    for name in CLEAR_FOLDERS:

        path = ROOT / name

        remaining = list(
            path.iterdir()
        ) if path.exists() else []

        if remaining:
            status = "NOT EMPTY"
            all_clear = False
        else:
            status = "EMPTY"

        print(
            f"  {name:<28} [{status}]"
        )

    print()

    if all_clear:
        print(
            "Generated project areas are clean."
        )
        print(
            "You can now restart from the new Geography "
            "production syllabus."
        )
    else:
        print(
            "WARNING: One or more cleanup folders still "
            "contain files. Review the list above."
        )


if __name__ == "__main__":
    main()