import asyncio
from unittest.mock import patch, MagicMock
from typing import List, Dict, Any

# Inject the provider to be tested
from backend.emergencies.services.search_providers.mapbox import MapboxProvider

async def test_mapbox_geocoding_success():
    """
    Test that MapboxProvider correctly calls Mapbox API and normalizes the response.
    """
    token = "test_token"
    provider = MapboxProvider(token=token)
    
    # Mock Mapbox API response (FeatureCollection)
    mock_response = {
        "type": "FeatureCollection",
        "features": [
            {
                "id": "address.1",
                "type": "Feature",
                "place_name": "Caracas, Venezuela",
                "center": [-66.9036, 10.4806],
                "properties": {
                    "address": "Caracas",
                    "category": "place"
                }
            }
        ]
    }

    # We use a context manager to mock aiohttp.ClientSession.get
    # Since aiohttp uses async context managers, we need a mock that supports __aenter__
    with patch('aiohttp.ClientSession.get') as mock_get:
        # Create a mock response object
        mock_resp = MagicMock()
        mock_resp.status = 200
        # Mock the .json() coroutine
        mock_resp.json = asyncio.CoroutineMock(return_value=mock_response) if hasattr(asyncio, 'CoroutineMock') else MagicMock()
        if not hasattr(asyncio, 'CoroutineMock'):
             # Fallback for older python: create a wrapper
             async def mock_json(): return mock_response
             mock_resp.json = mock_json

        
        # Make the mock_get return the mock_resp as an async context manager
        mock_get.return_value.__aenter__.return_value = mock_resp
        
        results = await provider.search("Caracas")
        
        assert len(results) == 1
        assert results[0]['title'] == "Caracas, Venezuela"
        assert results[0]['location'] == "Caracas, Venezuela"
        assert results[0]['metadata']['coords']['lng'] == -66.9036

async def test_mapbox_api_error_handling():
    """
    Test that MapboxProvider handles API errors gracefully.
    """
    token = "test_token"
    provider = MapboxProvider(token=token)
    
    with patch('aiohttp.ClientSession.get') as mock_get:
        mock_resp = MagicMock()
        mock_resp.status = 401 # Unauthorized
        mock_get.return_value.__aenter__.return_value = mock_resp
        
        results = await provider.search("Unknown")
        assert results == []

if __name__ == "__main__":
    async def run_tests():
        print("Running MapboxProvider tests...")
        try:
            await test_mapbox_geocoding_success()
            print("✓ test_mapbox_geocoding_success passed")
        except Exception as e:
            print(f"✗ test_mapbox_geocoding_success failed: {e}")
            import traceback
            traceback.print_exc()
            
        try:
            await test_mapbox_api_error_handling()
            print("✓ test_mapbox_api_error_handling passed")
        except Exception as e:
            print(f"✗ test_mapbox_api_error_handling failed: {e}")
            import traceback
            traceback.print_exc()

    asyncio.run(run_tests())
