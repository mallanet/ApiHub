import os
import django
from emergencies.services.providers.manager import DataSyncManager

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

def test_sync():
    print("Starting sync test...")
    manager = DataSyncManager()
    manager.run_full_sync()
    print("Sync completed. Checking record counts...")

    from emergencies.models import Persona, Incidente, CentroAcopio
    
    print(f"Persona count: {Persona.objects.count()}")
    print(f"Incidente count: {Incidente.objects.count()}")
    print(f"CentroAcopio count: {CentroAcopio.objects.count()}")

if __name__ == "__main__":
    test_sync()
