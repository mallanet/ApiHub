import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from emergencies.models import ApiEndpoint

endpoints_data = [
    {
        'provider_key': 'terremoto_vzla',
        'endpoint_key': 'missing',
        'url': 'https://api.terremotovenezuela.app/api/missing',
        'http_method': 'GET',
        'auth_method': 'NONE',
    },
    {
        'provider_key': 'red_ayuda',
        'endpoint_key': 'data',
        'url': 'https://redayudavenezuela.com/api/data',
        'http_method': 'POST',
        'auth_method': 'NONE',
    },
    {
        'provider_key': 'supabase',
        'endpoint_key': 'pets',
        'url': 'https://qbptipayhehmhhettxbl.supabase.co/rest/v1/pets',
        'http_method': 'GET',
        'auth_method': 'SUPABASE',
        'auth_env_key': 'SUPABASE_PUBLISHABLE_KEY',
    },
    {
        'provider_key': 'redh',
        'endpoint_key': 'missing',
        'url': 'https://api-redh.avapre.com/api/v1/public/missing-persons',
        'http_method': 'GET',
        'auth_method': 'NONE',
    },
    {
        'provider_key': 'mapbox',
        'endpoint_key': 'geocoding',
        'url': 'https://api.mapbox.com/geocoding/v5/mapbox.places',
        'http_method': 'GET',
        'auth_method': 'BEARER',
        'auth_env_key': 'MAPBOX_TOKEN',
    },
    {
        'provider_key': 'rapidapi',
        'endpoint_key': 'twitter_search',
        'url': 'https://twitter-api45.p.rapidapi.com/search.php',
        'http_method': 'GET',
        'auth_method': 'API_KEY',
        'auth_env_key': 'RAPIDAPI_KEY',
    },
    {
        'provider_key': 'rapidapi',
        'endpoint_key': 'instagram_search',
        'url': 'https://instagram-media-api.p.rapidapi.com/search/top',
        'http_method': 'POST',
        'auth_method': 'API_KEY',
        'auth_env_key': 'RAPIDAPI_KEY',
    },
    {
        'provider_key': 'rapidapi',
        'endpoint_key': 'tiktok_live',
        'url': 'https://tiktok-api23.p.rapidapi.com/api/live/stream',
        'http_method': 'GET',
        'auth_method': 'API_KEY',
        'auth_env_key': 'RAPIDAPI_KEY',
    },
    {
        'provider_key': 'rapidapi',
        'endpoint_key': 'twitter_replies',
        'url': 'https://twitter-api45.p.rapidapi.com/replies.php',
        'http_method': 'GET',
        'auth_method': 'API_KEY',
        'auth_env_key': 'RAPIDAPI_KEY',
    },
]

for data in endpoints_data:
    obj, created = ApiEndpoint.objects.update_or_create(
        provider_key=data['provider_key'],
        endpoint_key=data['endpoint_key'],
        defaults=data
    )
    print(f"{'Created' if created else 'Updated'} {obj}")

print("Successfully populated ApiEndpoints.")
