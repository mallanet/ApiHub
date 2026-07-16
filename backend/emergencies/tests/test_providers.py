from unittest import TestCase
from unittest.mock import Mock, patch
from emergencies.services.providers.base import BaseDataProvider

class MockProvider(BaseDataProvider):
    def get_config(self, mapping_type=None):
        return {
            'url': 'http://mock-api.com',
            'pagination_type': 'OFFSET',
            'limit': 10
        }
    def map_to_model(self, item, mapping_type=None):
        return Mock()

class TestBaseDataProvider(TestCase):
    def test_drain_pagination_stops_on_empty(self):
        provider = MockProvider()
        with patch('requests.get') as mock_get:
            # Return items then empty list
            mock_get.side_effect = [
                Mock(status_code=200, json=lambda: [{'id': 1}]),
                Mock(status_code=200, json=lambda: []),
            ]
            # Mock map_to_model to avoid DB calls
            provider.map_to_model = Mock()
            provider.sync()
            self.assertEqual(mock_get.call_count, 2)

class TestZonasSeguraProvider(TestCase):
    def test_get_config(self):
        from emergencies.services.providers.zonasegura import ZonasSeguraProvider
        provider = ZonasSeguraProvider()
        config = provider.get_config(mapping_type='patients')
        self.assertEqual(config['url'], 'https://zonasegurave.com/api/patients')
        self.assertEqual(config['pagination_type'], 'OFFSET')
        self.assertEqual(config['limit'], 40)
        self.assertIn('Authorization', config['headers'])

    def test_map_to_model(self):
        from emergencies.services.providers.zonasegura import ZonasSeguraProvider
        from emergencies.models import Persona
        provider = ZonasSeguraProvider()
        item = {'nombre': 'Juan', 'apellido': 'Perez'}
        with patch('emergencies.models.Persona.objects.update_or_create') as mock_update:
            provider.map_to_model(item)
            mock_update.assert_called_once()
            args, kwargs = mock_update.call_args
            self.assertEqual(kwargs['nombre_completo'], 'Juan Perez')
            self.assertEqual(kwargs['defaults']['fuente_datos'], 'zonasegura')

class TestSOSVenezuelaProvider(TestCase):
    def test_get_config(self):
        from emergencies.services.providers.sos_venezuela import SOSVenezuelaProvider
        provider = SOSVenezuelaProvider()
        config = provider.get_config()
        self.assertEqual(config['url'], 'https://sosvenezuela2026.com/api/persons/list')
        self.assertEqual(config['pagination_type'], 'OFFSET')
        self.assertEqual(config['limit'], 100)

    def test_map_to_model(self):
        from emergencies.services.providers.sos_venezuela import SOSVenezuelaProvider
        from emergencies.models import Persona
        provider = SOSVenezuelaProvider()
        item = {'name': 'Maria Garcia'}
        with patch('emergencies.models.Persona.objects.update_or_create') as mock_update:
            provider.map_to_model(item)
            mock_update.assert_called_once()
            args, kwargs = mock_update.call_args
            self.assertEqual(kwargs['nombre_completo'], 'Maria Garcia')
            self.assertEqual(kwargs['defaults']['fuente_datos'], 'sosvenezuela')

class TestSupabaseProvider(TestCase):
    def setUp(self):
        from emergencies.services.providers.supabase import SupabaseProvider
        self.provider = SupabaseProvider()

    def test_get_config_types(self):
        for mapping_type in ['buildings', 'damage_reports', 'necesidades', 'refugios', 'centros_acopio']:
            config = self.provider.get_config(mapping_type)
            self.assertIsNotNone(config)
            self.assertIn('url', config)
            self.assertIn('apikey', config['headers'])

    def test_map_buildings(self):
        from emergencies.models import Incidente
        item = {
            'id': 'b1', 'name': 'Edificio A', 'address': 'Calle 1', 'city': 'Caracas',
            'lat': 10.48, 'lng': -66.90, 'damage_level': 'severo', 'status': 'verificado'
        }
        with patch('emergencies.models.Incidente.objects.update_or_create') as mock_update:
            self.provider.map_to_model(item, mapping_type='buildings')
            mock_update.assert_called_once()
            _, kwargs = mock_update.call_args
            self.assertEqual(kwargs['fuente_url'], 'b1')
            self.assertEqual(kwargs['defaults']['tipo'], 'Edificio')
            self.assertEqual(kwargs['defaults']['nivel_urgencia'], 'Alta')
            self.assertTrue(kwargs['defaults']['verificado'])

    def test_map_damage_reports(self):
        from emergencies.models import Incidente
        item = {
            'id': 'd1', 'description': 'Muro caído', 
            'lat': 10.49, 'lng': -66.91, 'level': 'total'
        }
        with patch('emergencies.models.Incidente.objects.update_or_create') as mock_update:
            self.provider.map_to_model(item, mapping_type='damage_reports')
            mock_update.assert_called_once()
            _, kwargs = mock_update.call_args
            self.assertEqual(kwargs['fuente_url'], 'd1')
            self.assertEqual(kwargs['defaults']['tipo'], 'Reporte de Daño')
            self.assertEqual(kwargs['defaults']['nivel_urgencia'], 'Critica')

    def test_map_necesidades(self):
        from emergencies.models import Incidente
        item = {
            'id': 'n1', 'lugar': 'Sector X', 'que_necesitan': 'Agua'
        }
        with patch('emergencies.models.Incidente.objects.update_or_create') as mock_update:
            self.provider.map_to_model(item, mapping_type='necesidades')
            mock_update.assert_called_once()
            _, kwargs = mock_update.call_args
            self.assertEqual(kwargs['fuente_url'], 'n1')
            self.assertEqual(kwargs['defaults']['tipo'], 'Necesidad Urgente')

    def test_map_refugios(self):
        from emergencies.models import CentroAcopio
        item = {
            'nombre': 'Refugio Esperanza', 'direccion': 'Calle 2', 
            'contacto': '123456', 'lat': 10.50, 'lng': -66.92
        }
        with patch('emergencies.models.CentroAcopio.objects.update_or_create') as mock_update:
            self.provider.map_to_model(item, mapping_type='refugios')
            mock_update.assert_called_once()
            _, kwargs = mock_update.call_args
            self.assertEqual(kwargs['nombre'], 'Refugio Esperanza')
            self.assertIn('Refugio:', kwargs['defaults']['necesidades_actuales'])

    def test_map_centros_acopio(self):
        from emergencies.models import CentroAcopio
        item = {
            'id': 'c1', 'nombre': 'Acopio Central', 'necesitan': 'Alimentos'
        }
        with patch('emergencies.models.CentroAcopio.objects.update_or_create') as mock_update:
            self.provider.map_to_model(item, mapping_type='centros_acopio')
            mock_update.assert_called_once()
            _, kwargs = mock_update.call_args
            self.assertEqual(kwargs['nombre'], 'Acopio Central')
            self.assertEqual(kwargs['defaults']['necesidades_actuales'], 'Alimentos')

    def test_sync_pagination(self):
        with patch('requests.get') as mock_get:
            mock_get.side_effect = [
                Mock(status_code=200, json=lambda: [{'id': '1'}]),
                Mock(status_code=200, json=lambda: []),
            ]
            with patch.object(self.provider, 'map_to_model') as mock_map:
                self.provider.sync(mapping_type='buildings')
                self.assertEqual(mock_get.call_count, 2)
                mock_map.assert_called_once()
