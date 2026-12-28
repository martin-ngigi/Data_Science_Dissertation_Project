"""python manage.py run_pipeline [/path/to/2024_Finaccess_Publicdata.sav]

Repeats the whole analysis from the raw survey file: cleaning, statistics, models, charts and model export.
Without a path it reads the survey from FinAccess.zip, extracting it into data/ first if needed.
"""
import subprocess
import sys
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Runs the full research pipeline and refreshes research/results and artifacts."

    def add_arguments(self, parser):
        parser.add_argument("sav", nargs="?", help="Path to the 2024 FinAccess public data file (.sav); default: the file in FinAccess.zip")

    def handle(self, sav, **options):
        if sav is None and not settings.SURVEY_FILE.is_file():
            call_command("extract_data", stdout=self.stdout)
        path = Path(sav or settings.SURVEY_FILE).expanduser().resolve()
        if not path.is_file():
            raise CommandError(f"File not found: {path}")
        settings.RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        stages = [
            [["prep.py", str(path)]],
            [["stats.py"], ["transfers.py", str(path)], ["ml.py", "dig_excl"]],
            [["ml.py", "fin_excl"]],
            [["chart_data.py"], ["pwd_models.py"]],
            [["figures.py"], ["extra_figs.py"], ["more_figures.py"], ["train_models.py", str(settings.ARTIFACTS_DIR)]],
            [["extensions.py", str(settings.ARTIFACTS_DIR)], ["dashboard_figs.py"]],
            [["diagrams.py"], ["extension_figs.py"]],
        ]
        for stage in stages:
            running = []
            for args in stage:
                self.stdout.write("running " + args[0] + (f" {args[1]}" if args[0] == "ml.py" else ""))
                running.append((args[0], subprocess.Popen([sys.executable, *args], cwd=settings.RESEARCH_DIR)))
            failed = [name for name, process in running if process.wait() != 0]
            if failed:
                raise CommandError("Failed: " + ", ".join(failed))
        self.stdout.write(self.style.SUCCESS("Pipeline finished. Restart the server to load the new results."))
