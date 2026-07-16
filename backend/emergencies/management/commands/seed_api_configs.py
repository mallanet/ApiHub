from django.core.management.base import BaseCommand
from emergencies.services.providers.constants import API_CONFIG
from emergencies.models import ApiEndpoint

class Command(BaseCommand):
    help = 'Seeds the ApiEndpoint table from the hardcoded API_CONFIG'

    def handle(self, *args, **options):
        count = 0
        for provider_key, endpoints in API_CONFIG.items():
            for endpoint_key, config in endpoints.items():
                # Determine auth method and env key
                auth_method = ApiEndpoint.AuthMethod.NONE
                auth_env_key = None
                
                headers = config.get('headers', {})
                if 'apikey' in headers:
                    auth_method = ApiEndpoint.AuthMethod.SUPABASE
                    # Map to a specific env var based on the endpoint key
                    # e.g., supabase:buildings -> SUPABASE_API_KEY_BUILDINGS
                    auth_env_key = f"SUPABASE_API_KEY_{endpoint_key.upper()}"
                
                # In case of other providers that might have auth in the future, 
                # we can add more logic here.

                obj, created = ApiEndpoint.objects.update_or_create(
                    provider_key=provider_key, 
                    endpoint_key=endpoint_key, 
                    defaults={
                        'url': config['url'],
                        'params_config': config.get('params', {}),
                        'pagination_type': config.get('pagination', ApiEndpoint.PaginationType.NONE),
                        'response_type': ApiEndpoint.ResponseType.JSON,
                        'http_method': 'GET',
                        'auth_method': auth_method,
                        'auth_env_key': auth_env_key,
                    }
                )
                if created:
                    count += 1
                
        self.stdout.write(self.style.SUCCESS(f'Successfully seeded API configurations. Created {count} new endpoints.'))
