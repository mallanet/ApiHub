from unittest import TestCase
from unittest.mock import patch, Mock
from emergencies.services.providers.base import BaseDataProvider
from emergencies.services.config_service import ConfigService

class ConfigProvider(BaseDataProvider):
    def map_to_model(self, item, mapping_type=None):
        pass

class TestBaseDataProviderConfig(TestCase):
    def setUp(self):
        self.provider = ConfigProvider()

    @patch('emergencies.services.config_service.ConfigService.get_endpoint_config')
    def test_get_config_calls_config_service(self, mock_get_config):
        mock_get_config.return_value = {'url': 'http://test.com'}
        
        # Test default mapping_type
        config = self.provider.get_config()
        # ConfigProvider -> 'Config' -> 'config'
        mock_get_config.assert_called_with('config', 'default')
        self.assertEqual(config, {'url': 'http://test.com'})

    @patch('emergencies.services.config_service.ConfigService.get_endpoint_config')
    def test_get_config_with_mapping_type(self, mock_get_config):
        mock_get_config.return_value = {'url': 'http://test.com/api'}
        
        config = self.provider.get_config(mapping_type='buildings')
        mock_get_config.assert_called_with('config', 'buildings')
        self.assertEqual(config, {'url': 'http://test.com/api'})
