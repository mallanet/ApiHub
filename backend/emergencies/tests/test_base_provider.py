from unittest import TestCase
from unittest.mock import Mock, patch
from django.contrib.gis.geos import Point
from emergencies.services.providers.base import BaseDataProvider
from emergencies.models import Incidente

class MockProvider(BaseDataProvider):
    def get_config(self, mapping_type=None):
        return {
            'url': 'http://mock-api.com',
            'pagination_type': 'OFFSET',
            'limit': 10
        }
    def map_to_model(self, item, mapping_type=None):
        # This will be implemented by the test or mocked
        pass

class TestBaseDataProvider(TestCase):
    def setUp(self):
        self.provider = MockProvider()

    def test_drain_pagination_starts_at_zero_offset(self):
        with patch('requests.get') as mock_get:
            mock_get.return_value = Mock(status_code=200, json=lambda: [])
            self.provider.sync()
            args, kwargs = mock_get.call_args
            self.assertEqual(kwargs['params']['offset'], 0)

    def test_drain_pagination_stops_on_empty_list(self):
        with patch('requests.get') as mock_get:
            mock_get.side_effect = [
                Mock(status_code=200, json=lambda: [{'id': 1}]),
                Mock(status_code=200, json=lambda: []),
            ]
            self.provider.map_to_model = Mock()
            self.provider.sync()
            self.assertEqual(mock_get.call_count, 2)

    def test_drain_pagination_stops_on_none(self):
        with patch('requests.get') as mock_get:
            mock_get.side_effect = [
                Mock(status_code=200, json=lambda: [{'id': 1}]),
                Mock(status_code=200, json=lambda: None),
            ]
            self.provider.map_to_model = Mock()
            self.provider.sync()
            self.assertEqual(mock_get.call_count, 2)

    def test_parse_coordinates(self):
        lat, lon = "10.123", "-66.456"
        point = self.provider.parse_coordinates(lat, lon)
        self.assertIsInstance(point, Point)
        self.assertEqual(point.x, -66.456)
        self.assertEqual(point.y, 10.123)
        self.assertEqual(point.srid, 4326)

    def test_parse_coordinates_invalid(self):
        self.assertIsNone(self.provider.parse_coordinates(None, None))
        self.assertIsNone(self.provider.parse_coordinates("invalid", "invalid"))

    def test_save_record(self):
        with patch('emergencies.models.Incidente.objects.update_or_create') as mock_update:
            self.provider.save_record(
                Incidente, 
                source_id='src_123', 
                source_field='fuente_url', 
                tipo='Test', 
                descripcion='Desc'
            )
            mock_update.assert_called_once_with(
                fuente_url='src_123',
                defaults={'tipo': 'Test', 'descripcion': 'Desc'}
            )
