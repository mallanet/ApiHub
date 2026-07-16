### Task 2: Geocoder Service

**Files:**
- Create: `backend/emergencies/services/geocoder.py`
- Test: `backend/emergencies/tests/test_geocoder.py`

**Interfaces:**
- Produces: `get_coordinates(address: str) -> Optional[Point]`

- [ ] **Step 1: Write failing test for valid address**

```python
# backend/emergencies/tests/test_geocoder.py
from django.test import TestCase
from emergencies.services.geocoder import get_coordinates
from django.contrib.gis.geos import Point

class GeocoderTest(TestCase):
    def test_valid_address(self):
        coords = get_coordinates("La Guaira, Venezuela")
        self.assertIsInstance(coords, Point)
```

- [ ] **Step 2: Run test and verify failure**
Run: `sudo docker compose run --rm web python manage.py test emergencies.tests.test_geocoder`
Expected: FAIL (ImportError)

- [ ] **Step 3: Implement Geocoder using Nominatim**

```python
# backend/emergencies/services/geocoder.py
import requests
from django.contrib.gis.geos import Point

def get_coordinates(address):
    if not address:
        return None
    url = "https://nominatim.openstreetmap.org/search"
    params = {"q": address, "format": "json", "limit": 1}
    headers = {"User-Agent": "VeEarth-Emergency-Bot/1.0"}
    try:
        response = requests.get(url, params=params, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()
        if data:
            lat = float(data[0]['lat'])
            lon = float(data[0]['lon'])
            return Point(lon, lat)
    except Exception:
        pass
    return None
```

- [ ] **Step 4: Run test and verify pass**
Run: `sudo docker compose run --rm web python manage.py test emergencies.tests.test_geocoder`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/emergencies/services/geocoder.py backend/emergencies/tests/test_geocoder.py
git commit -m "feat: implement Nominatim geocoder service"
```
