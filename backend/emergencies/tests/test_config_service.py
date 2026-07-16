from django.test import TestCase
from unittest.mock import patch, MagicMock
import os
from emergencies.services.config_service import ConfigService
from emergencies.models import ApiEndpoint

class ConfigServiceTest(TestCase):
    @patch('os.getenv')
    @patch('emergencies.services.config_service.ApiEndpoint.objects.get')
    def test_get_endpoint_config_supabase(self, mock_get, mock_getenv):
        # Setup mock endpoint
        mock_endpoint = MagicMock(spec=ApiEndpoint)
        mock_endpoint.url = 'https://supabase.example.com/rest/v1/table'
        mock_endpoint.params_config = {'select': '*'}
        mock_endpoint.auth_method = 'SUPABASE'
        mock_endpoint.auth_env_key = 'SUPABASE_KEY'
        mock_endpoint.pagination_type = 'PAGE'
        mock_endpoint.field_mapping = {'remote_id': 'local_id'}
        mock_endpoint.http_method = 'GET'
        mock_endpoint.response_type = 'JSON'
        
        mock_get.return_value = mock_endpoint
        mock_getenv.return_value = 'mock_supabase_key'

        config = ConfigService.get_endpoint_config('supabase', 'buildings')

        self.assertEqual(config['url'], 'https://supabase.example.com/rest/v1/table')
        self.assertEqual(config['params'], {'select': '*'})
        self.assertEqual(config['headers']['apikey'], 'mock_supabase_key')
        self.assertEqual(config['pagination'], 'PAGE')
        self.assertEqual(config['mapping'], {'remote_id': 'local_id'})
        self.assertEqual(config['http_method'], 'GET')
        self.assertEqual(config['response_type'], 'JSON')
        mock_getenv.assert_called_once_with('SUPABASE_KEY')

    @patch('os.getenv')
    @patch('emergencies.services.config_service.ApiEndpoint.objects.get')
    def test_get_endpoint_config_bearer(self, mock_get, mock_getenv):
        # Setup mock endpoint
        mock_endpoint = MagicMock(spec=ApiEndpoint)
        mock_endpoint.url = 'https://api.example.com/data'
        mock_endpoint.params_config = {}
        mock_endpoint.auth_method = 'BEARER'
        mock_endpoint.auth_env_key = 'BEARER_TOKEN_KEY'
        mock_endpoint.pagination_type = 'NONE'
        mock_endpoint.field_mapping = {}
        mock_endpoint.http_method = 'GET'
        mock_endpoint.response_type = 'JSON'
        
        mock_get.return_value = mock_endpoint
        mock_getenv.return_value = 'mock_bearer_token'

        config = ConfigService.get_endpoint_config('example', 'default')

        self.assertEqual(config['headers']['Authorization'], 'Bearer mock_bearer_token')
        mock_getenv.assert_called_once_with('BEARER_TOKEN_KEY')

    @patch('os.getenv')
    @patch('emergencies.services.config_service.ApiEndpoint.objects.get')
    def test_get_endpoint_config_no_auth(self, mock_get, mock_getenv):
        # Setup mock endpoint
        mock_endpoint = MagicMock(spec=ApiEndpoint)
        mock_endpoint.url = 'https://public.example.com/data'
        mock_endpoint.params_config = {}
        mock_endpoint.auth_method = 'NONE'
        mock_endpoint.auth_env_key = None
        mock_endpoint.pagination_type = 'NONE'
        mock_endpoint.field_mapping = {}
        mock_endpoint.http_method = 'GET'
        mock_endpoint.response_type = 'JSON'
        
        mock_get.return_value = mock_endpoint

        config = ConfigService.get_endpoint_config('public', 'default')

        self.assertIsNone(config['headers']['apikey'])
        self.assertIsNone(config['headers']['Authorization'])
        mock_getenv.assert_not_called()
