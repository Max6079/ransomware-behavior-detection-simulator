"""Tests for the harmless simulator and its safety checks (simulator.py)."""

import os

import pytest

from simulator import (
    BASELINE_FILE_NAMES,
    LOCKED_FILE_COUNT,
    SIMULATED_FILE_COUNT,
    create_baseline_files,
    list_files,
    remove_test_folder,
    reset_test_folder,
    safe_path,
    simulate_ransomware,
)


def make_test_folder(tmp_path):
    folder = tmp_path / "test_files"
    folder.mkdir()
    return folder


def test_create_baseline_files_creates_five_dummy_files(tmp_path):
    folder = make_test_folder(tmp_path)
    create_baseline_files(str(folder))

    assert list_files(str(folder)) == sorted(BASELINE_FILE_NAMES)
    assert len(BASELINE_FILE_NAMES) == 5


def test_create_baseline_files_does_not_overwrite_existing_files(tmp_path):
    folder = make_test_folder(tmp_path)
    create_baseline_files(str(folder))
    (folder / "notes.txt").write_text("my own notes", encoding="utf-8")

    create_baseline_files(str(folder))

    assert (folder / "notes.txt").read_text(encoding="utf-8") == "my own notes"


def test_simulation_creates_modifies_and_renames_dummy_files(tmp_path):
    folder = make_test_folder(tmp_path)
    create_baseline_files(str(folder))

    result = simulate_ransomware(str(folder), step_delay=0)

    assert result == {"created": 50, "modified": 100, "renamed": 10, "stopped_early": False}
    assert SIMULATED_FILE_COUNT == 50
    assert LOCKED_FILE_COUNT == 10

    names = list_files(str(folder))
    # 5 baseline files + 40 remaining .txt files + 10 .locked files
    assert len(names) == 5 + 40 + 10
    assert "document_01.locked" in names
    assert "document_10.locked" in names
    assert "document_11.txt" in names
    assert "document_50.txt" in names

    # Only harmless text was written.
    content = (folder / "document_11.txt").read_text(encoding="utf-8")
    assert "overwritten by the harmless simulator" in content


def test_simulation_never_touches_files_outside_the_test_folder(tmp_path):
    folder = make_test_folder(tmp_path)
    create_baseline_files(str(folder))
    outside_file = tmp_path / "outside.txt"
    outside_file.write_text("do not touch", encoding="utf-8")

    simulate_ransomware(str(folder), step_delay=0)

    assert outside_file.read_text(encoding="utf-8") == "do not touch"
    # The baseline dummy files are left as they are.
    assert "harmless dummy file" in (folder / "notes.txt").read_text(encoding="utf-8")


def test_simulation_can_be_repeated(tmp_path):
    folder = make_test_folder(tmp_path)
    create_baseline_files(str(folder))

    first = simulate_ransomware(str(folder), step_delay=0)
    names_after_first = list_files(str(folder))

    second = simulate_ransomware(str(folder), step_delay=0)
    names_after_second = list_files(str(folder))

    assert first == second
    assert names_after_first == names_after_second
    assert len(names_after_second) == 55


def test_simulation_can_stop_early(tmp_path):
    folder = make_test_folder(tmp_path)
    create_baseline_files(str(folder))

    result = simulate_ransomware(str(folder), should_stop=lambda: True, step_delay=0)

    assert result["stopped_early"] is True
    assert result["created"] == 0
    assert result["modified"] == 0
    assert result["renamed"] == 0


def test_reset_removes_generated_files_and_restores_baseline(tmp_path):
    folder = make_test_folder(tmp_path)
    create_baseline_files(str(folder))
    simulate_ransomware(str(folder), step_delay=0)
    assert len(list_files(str(folder))) == 55

    deleted = reset_test_folder(str(folder))

    assert deleted == 55
    assert list_files(str(folder)) == sorted(BASELINE_FILE_NAMES)


def test_reset_leaves_subfolders_alone(tmp_path):
    folder = make_test_folder(tmp_path)
    create_baseline_files(str(folder))
    subfolder = folder / "keep_me"
    subfolder.mkdir()
    (subfolder / "inside.txt").write_text("still here", encoding="utf-8")

    reset_test_folder(str(folder))

    assert (subfolder / "inside.txt").exists()


def test_safe_path_allows_files_inside_the_folder(tmp_path):
    folder = make_test_folder(tmp_path)
    assert safe_path(str(folder), "notes.txt") == os.path.join(str(folder), "notes.txt")


@pytest.mark.parametrize(
    "bad_name",
    ["..\\outside.txt", "../outside.txt", "subfolder/../../outside.txt"],
)
def test_safe_path_refuses_to_leave_the_folder(tmp_path, bad_name):
    folder = make_test_folder(tmp_path)
    with pytest.raises(ValueError):
        safe_path(str(folder), bad_name)


def test_safe_path_refuses_absolute_paths_outside(tmp_path):
    folder = make_test_folder(tmp_path)
    outside_file = tmp_path / "outside.txt"
    with pytest.raises(ValueError):
        safe_path(str(folder), str(outside_file))


def test_safe_path_refuses_the_folder_itself(tmp_path):
    folder = make_test_folder(tmp_path)
    with pytest.raises(ValueError):
        safe_path(str(folder), ".")


def test_reset_refuses_a_folder_with_another_name(tmp_path):
    folder = tmp_path / "important_documents"
    folder.mkdir()
    (folder / "keep.txt").write_text("keep me", encoding="utf-8")

    with pytest.raises(ValueError):
        reset_test_folder(str(folder))

    assert (folder / "keep.txt").exists()


def test_simulation_refuses_a_folder_with_another_name(tmp_path):
    folder = tmp_path / "not_the_test_folder"
    folder.mkdir()
    with pytest.raises(ValueError):
        simulate_ransomware(str(folder), step_delay=0)


def test_remove_test_folder_deletes_the_whole_folder(tmp_path):
    folder = make_test_folder(tmp_path)
    create_baseline_files(str(folder))
    simulate_ransomware(str(folder), step_delay=0)
    subfolder = folder / "nested"
    subfolder.mkdir()
    (subfolder / "inside.txt").write_text("nested file", encoding="utf-8")

    removed = remove_test_folder(str(folder), delay=0)

    assert removed is True
    assert not folder.exists()
    # Files next to the test folder are never touched.
    assert tmp_path.exists()


def test_remove_test_folder_ignores_a_missing_folder(tmp_path):
    folder = tmp_path / "test_files"
    assert remove_test_folder(str(folder)) is True


def test_remove_test_folder_refuses_a_folder_with_another_name(tmp_path):
    folder = tmp_path / "important_documents"
    folder.mkdir()
    (folder / "keep.txt").write_text("keep me", encoding="utf-8")

    with pytest.raises(ValueError):
        remove_test_folder(str(folder))

    assert (folder / "keep.txt").exists()
