"""
simulator.py
------------
Creates harmless "ransomware-like" activity inside the dedicated test folder.

Safety rules
~~~~~~~~~~~~
* Every file operation goes through ``safe_path()``, which refuses any path
  that is not directly inside the test folder.
* Only plain text is written.  Nothing is encrypted.
* Only the simulator's own ``document_XX.txt`` and ``document_XX.locked``
  files are created, modified or renamed.  The small baseline dummy files
  are only created (if missing) and removed by "Reset Test Folder".
* The test folder is created fresh with the baseline dummy files when the
  application starts, and the whole ``test_files`` folder is deleted again
  when the application closes.
"""

import os
import shutil
import time

TEST_FOLDER_NAME = "test_files"          # the only folder we ever touch
SIMULATED_FILE_COUNT = 50                # "approximately 50 dummy files"
LOCKED_FILE_COUNT = 10                   # how many files get renamed to .locked
BASELINE_FILE_NAMES = ["welcome.txt", "notes.txt", "todo.txt", "budget.txt", "diary.txt"]
STEP_DELAY_SECONDS = 0.01                # small pause so the activity is visible


def safe_path(folder, file_name):
    """Return folder/file_name, but only if it stays inside folder.

    Raises ValueError for anything that would point outside the test folder
    (for example "..\\important.docx" or "C:\\Windows\\system.ini").
    """
    folder = os.path.abspath(folder)
    target = os.path.abspath(os.path.join(folder, file_name))

    # commonpath() gives the shared part of both paths.  If it is not the
    # test folder itself, the target is outside and we refuse to use it.
    if os.path.commonpath([folder, target]) != folder or target == folder:
        raise ValueError("Refusing to touch a file outside the test folder: " + target)

    return target


def check_test_folder(folder):
    """Only a folder that is literally called 'test_files' may be used.

    This is a simple extra safety net: even if a wrong path were passed to
    reset_test_folder() by mistake, a normal folder would not be wiped.
    """
    folder = os.path.abspath(folder)
    if os.path.basename(folder) != TEST_FOLDER_NAME:
        raise ValueError("Refusing to use a folder that is not named 'test_files': " + folder)
    return folder


def list_files(folder):
    """Return the sorted names of all files directly inside the folder."""
    if not os.path.isdir(folder):
        return []
    names = []
    for name in sorted(os.listdir(folder)):
        if os.path.isfile(os.path.join(folder, name)):
            names.append(name)
    return names


def create_baseline_files(folder):
    """Create the small set of harmless dummy files used for normal demos.

    Existing files are left untouched, so this can be called every time the
    application starts.
    """
    os.makedirs(folder, exist_ok=True)
    for name in BASELINE_FILE_NAMES:
        path = safe_path(folder, name)
        if not os.path.exists(path):
            with open(path, "w", encoding="utf-8") as file:
                file.write("This is a harmless dummy file for the simulator: " + name + "\n")


def reset_test_folder(folder):
    """Delete every file inside the test folder and recreate the baseline files.

    Sub-folders (if the user created any) are left alone.  Returns the number
    of files that were deleted.
    """
    folder = check_test_folder(folder)
    os.makedirs(folder, exist_ok=True)

    deleted = 0
    for name in os.listdir(folder):
        path = safe_path(folder, name)
        if os.path.isfile(path):
            os.remove(path)
            deleted += 1

    create_baseline_files(folder)
    return deleted


def remove_test_folder(folder, attempts=5, delay=0.1):
    """Delete the whole test folder (used when the application closes).

    Only a folder that is literally called 'test_files' is accepted, so a
    wrong path can never delete anything else.  A missing folder counts as
    success.  On Windows a file can be locked for a moment (for example by
    an open Explorer window), so deletion is retried a few times.
    Returns True when the folder is gone.
    """
    folder = check_test_folder(folder)
    for attempt in range(attempts):
        if not os.path.isdir(folder):
            return True
        shutil.rmtree(folder, ignore_errors=True)
        if not os.path.exists(folder):
            return True
        if delay > 0 and attempt < attempts - 1:
            time.sleep(delay)
    return not os.path.exists(folder)


def simulate_ransomware(folder, should_stop=None, step_delay=STEP_DELAY_SECONDS):
    """Run one harmless simulation inside the test folder.

    Steps:
      1. Remove simulator files left over from an earlier run.
      2. Create 50 dummy text files.
      3. Overwrite their contents twice, quickly ("encryption-like" burst).
      4. Rename 10 of them to ".locked", like typical ransomware does.

    ``should_stop`` is an optional function that returns True when the user
    wants to stop early.  ``step_delay`` is the pause after each file
    operation (0 makes tests run instantly).

    Returns a dictionary describing what was done.
    """
    folder = check_test_folder(folder)
    os.makedirs(folder, exist_ok=True)

    created = 0
    modified = 0
    renamed = 0

    def stopping():
        return should_stop is not None and should_stop()

    def pause():
        if step_delay > 0:
            time.sleep(step_delay)

    def result(stopped_early):
        return {
            "created": created,
            "modified": modified,
            "renamed": renamed,
            "stopped_early": stopped_early,
        }

    # Step 1: clean up simulator files from an earlier run, so every run
    # starts from the same state and can be repeated safely.
    for name in os.listdir(folder):
        is_simulator_file = name.startswith("document_") and (
            name.endswith(".txt") or name.endswith(".locked")
        )
        if is_simulator_file:
            path = safe_path(folder, name)
            if os.path.isfile(path):
                os.remove(path)
                pause()

    # Step 2: create 50 fresh dummy text files.
    file_names = []
    for number in range(1, SIMULATED_FILE_COUNT + 1):
        file_names.append("document_" + str(number).zfill(2) + ".txt")

    for name in file_names:
        if stopping():
            return result(True)
        path = safe_path(folder, name)
        with open(path, "w", encoding="utf-8") as file:
            file.write(name + " - original dummy content\n")
        created += 1
        pause()

    # Step 3: rapidly overwrite the contents twice.  This is the harmless
    # "encryption-like" burst: the text simply changes to different text.
    for round_number in (1, 2):
        for name in file_names:
            if stopping():
                return result(True)
            path = safe_path(folder, name)
            with open(path, "w", encoding="utf-8") as file:
                file.write(
                    name + " - overwritten by the harmless simulator, pass "
                    + str(round_number) + "\n"
                )
            modified += 1
            pause()

    # Step 4: rename some files to ".locked" to demonstrate suspicious
    # renaming behaviour.
    for name in file_names[:LOCKED_FILE_COUNT]:
        if stopping():
            return result(True)
        new_name = name.replace(".txt", ".locked")
        old_path = safe_path(folder, name)
        new_path = safe_path(folder, new_name)
        if os.path.exists(new_path):
            os.remove(new_path)  # leftover from an interrupted earlier run
        os.rename(old_path, new_path)
        renamed += 1
        pause()

    return result(False)
