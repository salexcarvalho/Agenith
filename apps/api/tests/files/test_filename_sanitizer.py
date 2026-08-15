"""Unit tests for filename_sanitizer.py (feature 008, T013, FR-004)."""
from agenith.files.domain.filename_sanitizer import sanitize_filename


class TestSanitizeFilename:
    def test_strips_path_separators(self):
        assert "/" not in sanitize_filename("../../etc/passwd")
        assert "\\" not in sanitize_filename("C:\\Windows\\System32\\evil.dll")

    def test_strips_control_characters(self):
        result = sanitize_filename("bad\x00name\x1f.txt")
        assert "\x00" not in result
        assert "\x1f" not in result

    def test_preserves_original_filename_argument_unmutated(self):
        original = "../weird name!.txt"
        sanitize_filename(original)
        assert original == "../weird name!.txt"

    def test_normal_filename_survives_recognizably(self):
        result = sanitize_filename("report-final_v2.pdf")
        assert result.endswith(".pdf")
        assert "report" in result

    def test_empty_or_fully_unsafe_name_falls_back(self):
        assert sanitize_filename("") != ""
        assert sanitize_filename("///") != ""

    def test_overlong_name_is_bounded(self):
        result = sanitize_filename("a" * 500 + ".txt")
        assert len(result) <= 200
