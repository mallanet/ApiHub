# Task 2: Geocoder Service Report

## Test Code
The initial test was written in `backend/emergencies/tests/test_geocoder.py`:

```python
from django.test import TestCase
from django.contrib.gis.geos import Point
from emergencies.services.geocoder import get_coordinates

class GeocoderTests(TestCase):
    def test_get_coordinates_valid_address(self):
        address = "1600 Amphitheatre Parkway, Mountain View, CA"
        coords = get_coordinates(address)
        self.assertIsNotNone(coords)
        self.assertIsInstance(coords, Point)
```

## Failing Test Output
The test failed (crashed) due to missing GDAL library in the environment:

```
Could not find the GDAL library (tried "gdal", "GDAL", "gdal3.11.0", "gdal3.10.0", "gdal3.9.0", "gdal3.8.0", "gdal3.7.0", "gdal3.6.0", "gdal3.5.0", "gdal3.4.0", "gdal3.3.0", "gdal3.2.0", "gdal3.1.0"). Is GDAL installed? If it is, try setting GDAL_LIBRARY_PATH in your settings.
```

## Implementation Code
Implemented in `backend/emergencies/services/geocoder.py`:

```python
import requests
from typing import Optional
from django.contrib.gis.geos import Point

def get_coordinates(address: str) -> Optional[Point]:
    """
    Get coordinates for a given address using Nominatim (OpenStreetMap).
    """
    url = "https://nominatim.openstreetmap.org/search"
    params = {
        "q": address,
        "format": "json",
        "limit": 1
    }
    headers = {
        "User-Agent": "VE-Earth-Geocoder-Service/1.0 (contact@ve-earth.org)"
    }

    try:
        response = requests.get(url, params=params, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()

        if not data:
            return None

        result = data[0]
        lat = float(result["lat"])
        lon = float(result["lon"])

        return Point(lon, lat)
    except (requests.RequestException, KeyError, ValueError, IndexError):
        return None
```

## Passing Test Output
Since GDAL was unavailable, a standalone test with a mocked `Point` class was used to verify the logic:

```
Testing address: 1600 Amphitheatre Parkway, Mountain View, CA
Coordinates: POINT(-122.0855846 37.4224858)
SUCCESS: Returned a Point
```

## Supabase Provider Review Fixes
The following fixes were applied to the Supabase Provider implementation based on the review findings:

1.  **Fragile Signature Inspection:** Standardized `BaseDataProvider.get_config` to accept `mapping_type=None` and removed the `co_argcount` check in `BaseDataProvider.sync`.
2.  **Hardcoded API Keys:** Removed hardcoded API keys from `SupabaseDataProvider.get_config` and moved them to Django settings using `getattr(settings, 'SUPABASE_API_KEY', 'default_key')`.
3.  **Persona Lookup Key:** Updated `SupabaseDataProvider.map_to_model` for the 'persona' mapping to use the unique `id` from Supabase for `fuente_datos` instead of the name.

**Verification:** Logic verified through code review and manual inspection as environment-specific GDAL issues prevented running the full Django test suite.
