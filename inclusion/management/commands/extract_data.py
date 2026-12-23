"""python manage.py extract_data [--archive FinAccess.zip]

Unpacks the 2024 FinAccess survey files into data/, which git ignores, so that the pipeline can read the .sav file.
macOS metadata (__MACOSX, .DS_Store) is left out.
"""
import zipfile
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Extracts FinAccess.zip into data/ for the research pipeline."

    def add_arguments(self, parser):
        parser.add_argument("--archive", default=str(settings.DATA_ZIP), help="Path to the zip file (default: FinAccess.zip in the project)")

    def handle(self, archive, **options):
        path = Path(archive).expanduser().resolve()
        if not path.is_file():
            raise CommandError(f"File not found: {path}")
        try:
            with zipfile.ZipFile(path) as zipped:
                names = [n for n in zipped.namelist() if not n.startswith("__MACOSX/") and not n.endswith(".DS_Store")]
                zipped.extractall(settings.DATA_DIR, members=names)
        except zipfile.BadZipFile as error:
            raise CommandError(f"Not a valid zip file: {path}") from error
        if not settings.SURVEY_FILE.is_file():
            raise CommandError(f"{path.name} has no {settings.SURVEY_FILE.relative_to(settings.DATA_DIR)}")
        self.stdout.write(self.style.SUCCESS(f"Extracted {len(names)} entries to {settings.DATA_DIR}"))
