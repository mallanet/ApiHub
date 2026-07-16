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
