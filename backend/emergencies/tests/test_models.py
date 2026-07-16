from django.test import TestCase
from emergencies.models import ApiEndpoint

class ApiEndpointModelTest(TestCase):
    def test_create_api_endpoint(self):
        """Test that an ApiEndpoint can be created and retrieved."""
        endpoint = ApiEndpoint.objects.create(
            provider_key='test_provider',
            endpoint_key='test_endpoint',
            url='https://api.example.com/data',
            http_method='GET',
            auth_method=ApiEndpoint.AuthMethod.API_KEY,
            auth_env_key='TEST_API_KEY',
            params_config={'q': 'test'},
            pagination_type=ApiEndpoint.PaginationType.PAGE,
            response_type=ApiEndpoint.ResponseType.JSON,
            field_mapping={'remote_id': 'local_id'},
            is_active=True
        )
        
        retrieved = ApiEndpoint.objects.get(provider_key='test_provider', endpoint_key='test_endpoint')
        self.assertEqual(retrieved.url, 'https://api.example.com/data')
        self.assertEqual(retrieved.auth_method, 'API_KEY')
        self.assertEqual(retrieved.field_mapping, {'remote_id': 'local_id'})

    def test_unique_constraint(self):
        """Test that the unique_together constraint on provider_key and endpoint_key is enforced."""
        ApiEndpoint.objects.create(
            provider_key='provider1',
            endpoint_key='endpoint1',
            url='https://api1.com'
        )
        
        from django.db import IntegrityError
        with self.assertRaises(IntegrityError):
            ApiEndpoint.objects.create(
                provider_key='provider1',
                endpoint_key='endpoint1',
                url='https://api2.com'
            )
