import os
from django.conf import settings
from emergencies.models import ApiEndpoint

class ConfigService:
    @staticmethod
    def get_endpoint_config(provider_key, endpoint_key='default'):
        """
        Retrieves the API endpoint configuration from the database and 
        resolves authentication secrets from environment variables.
        """
        try:
            endpoint = ApiEndpoint.objects.get(provider_key=provider_key, endpoint_key=endpoint_key)
        except ApiEndpoint.DoesNotExist:
            # In a real scenario, we might want to handle this more gracefully or log it.
            # For now, we'll let the exception bubble up or return None.
            raise

        # Resolve auth secret from env
        auth_value = None
        if endpoint.auth_env_key:
            auth_value = os.getenv(endpoint.auth_env_key)
            
        return {
            'url': endpoint.url,
            'params': endpoint.params_config,
            'headers': {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'apikey': auth_value if endpoint.auth_method == 'SUPABASE' else None,
                'Authorization': f"Bearer {auth_value}" if endpoint.auth_method == 'BEARER' else None
            },
            'pagination': endpoint.pagination_type,
            'mapping': endpoint.field_mapping,
            'http_method': endpoint.http_method,
            'response_type': endpoint.response_type
        }
