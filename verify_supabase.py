import sys
from unittest.mock import MagicMock, patch

# Mock Django and GIS before importing the provider
sys.modules['django'] = MagicMock()
sys.modules['django.contrib.gis'] = MagicMock()
sys.modules['django.contrib.gis.geos'] = MagicMock()
sys.modules['emergencies.models'] = MagicMock()

from django.contrib.gis.geos import Point
from emergencies.models import Persona, Incidente, CentroAcopio

# Define the provider logic here or import it
# To import it, we need to ensure the path is correct
import os
sys.path.append(os.path.abspath('backend'))
from emergencies.services.providers.supabase import SupabaseDataProvider

def test_mapping():
    print("Testing SupabaseDataProvider mapping...")
    provider = SupabaseDataProvider(api_key="test_key")
    
    # Test Persona
    print("Testing Persona mapping...")
    persona_item = {'name': 'John Doe', 'status': 'active', 'lat': 10, 'lng': -67}
    with patch('emergencies.models.Persona.objects.update_or_create') as mock_update:
        provider.map_to_model(persona_item, mapping_type='persona')
        mock_update.assert_called_once()
        args, kwargs = mock_update.call_args
        assert kwargs['defaults']['nombre_completo'] == 'John Doe'
        print("✅ Persona mapping passed")

    # Test Incidente
    print("Testing Incidente mapping...")
    incidente_item = {'id': '123', 'kind': 'Flood', 'description': 'Water in street', 'lat': 11, 'lng': -68}
    with patch('emergencies.models.Incidente.objects.update_or_create') as mock_update:
        provider.map_to_model(incidente_item, mapping_type='incidente')
        mock_update.assert_called_once()
        args, kwargs = mock_update.call_args
        assert kwargs['defaults']['tipo'] == 'Flood'
        assert kwargs['defaults']['descripcion'] == 'Water in street'
        print("✅ Incidente mapping passed")

    # Test CentroAcopio
    print("Testing CentroAcopio mapping...")
    acopio_item = {'nombre': 'Centro A', 'acepta': 'Food', 'necesitan': 'Water', 'lat': 12, 'lng': -69}
    with patch('emergencies.models.CentroAcopio.objects.update_or_create') as mock_update:
        provider.map_to_model(acopio_item, mapping_type='acopio')
        mock_update.assert_called_once()
        args, kwargs = mock_update.call_args
        assert kwargs['defaults']['nombre'] == 'Centro A'
        assert 'Acepta: Food' in kwargs['defaults']['necesidades_actuales']
        print("✅ CentroAcopio mapping passed")

    print("\nAll mappings verified successfully!")

if __name__ == "__main__":
    try:
        test_mapping()
    except AssertionError as e:
        print(f"❌ Assertion failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
