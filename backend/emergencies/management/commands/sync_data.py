import logging
from django.core.management.base import BaseCommand
from emergencies.services.providers.manager import DataSyncManager
import subprocess
import os

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Orchestrates raw data collection, validation, and database synchronization'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("🚀 Starting Integrated Data Pipeline..."))

        # --- PHASE 1: Raw Data Collection ---
        self.stdout.write("\n--- Phase 1: Collecting Raw JSON Dumps ---")
        try:
            # The scripts are in the root of the backend directory
            # /code/collect_raw_data.py
            root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
            result = subprocess.run(
                ['python3', 'collect_raw_data.py'], 
                cwd=root_dir,
                capture_output=True, 
                text=True, 
                check=True
            )
            self.stdout.write(result.stdout)
            self.stdout.write(self.style.SUCCESS("✅ Raw data collected successfully."))
        except subprocess.CalledProcessError as e:
            self.stdout.write(self.style.ERROR(f"❌ Raw data collection failed: {e.stderr}"))
            self.stdout.write("Continuing to sync existing local data...")

        # --- PHASE 2: Validation (Optional/Informational) ---
        self.stdout.write("\n--- Phase 2: Validating Raw Data Structures ---")
        try:
            root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
            subprocess.run(
                ['python3', 'verify_api_structures.py'],
                cwd=root_dir,
                capture_output=True,
                text=True,
                check=True
            )
            self.stdout.write(self.style.SUCCESS("✅ API structures verified. Report updated in api_verification_report.md"))
        except Exception as e:
            self.stdout.write(self.style.WARNING(f"⚠️ Validation report could not be generated: {e}"))

        # --- PHASE 3: Database Synchronization ---
        self.stdout.write("\n--- Phase 3: Synchronizing Raw Data to Database ---")
        try:
            # Now the providers (which we refactored to read from files) 
            # will process the JSONs created in Phase 1.
            sync_manager = DataSyncManager()
            sync_manager.run_full_sync()
            self.stdout.write(self.style.SUCCESS("✅ Database synchronization completed successfully."))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"❌ Database synchronization failed: {e}"))

        # --- PHASE 4: Social Media Pipeline ---
        self.stdout.write("\n--- Phase 4: Processing Social Media Feeds ---")
        try:
            from emergencies.services.scrapers import run_social_pipeline
            run_social_pipeline()
            self.stdout.write(self.style.SUCCESS("✅ Social media pipeline completed successfully."))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"❌ Social media pipeline failed: {e}"))

        self.stdout.write("\n" + "="*50)
        self.stdout.write(self.style.SUCCESS("🏁 Integrated pipeline finished."))
        self.stdout.write("="*50)
