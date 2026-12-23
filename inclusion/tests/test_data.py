import tempfile
import zipfile
from io import StringIO
from pathlib import Path

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, override_settings


class ExtractDataTests(SimpleTestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.target = self.folder / "data"
        self.settings = self.enterContext(override_settings(DATA_DIR=self.target, SURVEY_FILE=self.target / "FinAccess" / "survey.sav"))

    def archive(self, entries):
        path = self.folder / "FinAccess.zip"
        with zipfile.ZipFile(path, "w") as zipped:
            for name in entries:
                zipped.writestr(name, "x")
        return str(path)

    def test_extracts_the_survey_without_macos_metadata(self):
        call_command("extract_data", archive=self.archive(["FinAccess/survey.sav", "FinAccess/.DS_Store", "__MACOSX/FinAccess/._survey.sav"]), stdout=StringIO())
        self.assertEqual(sorted(p.relative_to(self.target).as_posix() for p in self.target.rglob("*") if p.is_file()), ["FinAccess/survey.sav"])

    def test_fails_when_the_survey_is_missing(self):
        with self.assertRaisesMessage(CommandError, "has no FinAccess/survey.sav"):
            call_command("extract_data", archive=self.archive(["FinAccess/report.pdf"]), stdout=StringIO())

    def test_fails_for_a_missing_or_broken_file(self):
        with self.assertRaisesMessage(CommandError, "File not found"):
            call_command("extract_data", archive=str(self.folder / "none.zip"))
        broken = self.folder / "broken.zip"
        broken.write_text("not a zip")
        with self.assertRaisesMessage(CommandError, "Not a valid zip file"):
            call_command("extract_data", archive=str(broken))
