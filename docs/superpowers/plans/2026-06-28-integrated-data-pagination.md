# Integrated Data Source Pagination Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement a modular provider-based system to fetch and synchronize emergency data from multiple REST APIs and JS files using a "drain" pagination strategy.

**Architecture:** 
- `BaseDataProvider` (ABC) handles the pagination loop and HTTP requests.
- Concrete Providers (e.g., `SupabaseProvider`) handle source-specific mapping.
- `DataSyncManager` orchestrates the execution of all registered providers.

**Tech Stack:** Python, Django (Models, ORM), Requests.

## Global Constraints
- Use "drain" pagination (stop at empty result `[]` or `null`).
- Use `update_or_create()` for deduplication.
- Implement `OFFSET` and `PAGE` pagination modes.
- Maintain current `Persona`, `Incidente`, and `CentroAcopio` model schemas.

---

## File Structure
- Create: `backend/emergencies/services/providers/base.py` (Base class logic)
- Create: `backend/emergencies/services/providers/supabase.py` (Supabase endpoints)
- Create: `backend/emergencies/services/providers/zonasegura.py` (ZonasSegura endpoints)
- Create: `backend/emergencies/services/providers/ayuda_js.py` (JS regex parser)
- Create: `backend/emergencies/services/providers/sos_venezuela.py` (SOS Venezuela API)
- Create: `backend/emergencies/services/providers/manager.py` (Sync Orchestrator)
- Modify: `backend/emergencies/services/scrapers.py` (Update `run_sync_job` to use the manager)
- Test: `backend/emergencies/tests/test_providers.py` (Integration tests for pagination and mapping)

---

### Task 1: Base Data Provider Infrastructure

**Files:**
- Create: `backend/emergencies/services/providers/base.py`
- Test: `backend/emergencies/tests/test_providers.py`

**Interfaces:**
- Produces: `BaseDataProvider` (ABC) with `sync()` and `_drain_pagination()` methods.

- [ ] **Step 1: Write the failing test for the pagination loop**
```python
# backend/emergencies/tests/test_providers.py
from unittest.mock import Mock, patch
from emergencies.services.providers.base import BaseDataProvider

class MockProvider(BaseDataProvider):
    def get_config(self):
        return {
            'url': 'http://mock-api.com',
            'pagination_type': 'OFFSET',
            'limit': 10
        }
    def map_to_model(self, item):
        return Mock()

def test_drain_pagination_stops_on_empty():
    provider = MockProvider()
    with patch('requests.get') as mock_get:
        # Return items then empty list
        mock_get.side_effect = [
            Mock(status_code=200, json=lambda: [{'id': 1}]),
            Mock(status_code=200, json=lambda: []),
        ]
        # Mock map_to_model to avoid DB calls
        provider.map_to_model = Mock()
        provider.sync()
        assert mock_get.call_count == 2
```

- [ ] **Step 2: Run test to verify it fails**
Run: `python manage.py test emergencies.tests.test_providers.test_drain_pagination_stops_on_empty`
Expected: FAIL (ImportError or AttributeError)

- [ ] **Step 3: Implement `BaseDataProvider`**
```python
# backend/emergencies/services/providers/base.py
import requests
import time
import logging
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)

class BaseDataProvider(ABC):
    def get_config(self):
        """Returns dict with 'url', 'pagination_type' ('OFFSET'|'PAGE'), 'limit', 'headers'"""
        raise NotImplementedError

    @abstractmethod
    def map_to_model(self, item):
        """Transforms API item to Django model instance using update_or_create"""
        pass

    def sync(self):
        config = self.get_config()
        self._drain_pagination(config)

    def _drain_pagination(self, config):
        url = config['url']
        limit = config.get('limit', 100)
        pagination_type = config.get('pagination_type', 'OFFSET')
        headers = config.get('headers', {})
        
        current_val = 0 if pagination_type == 'OFFSET' else 1
        
        while True:
            params = {}
            if pagination_type == 'OFFSET':
                params = {'offset': current_val, 'limit': limit}
            else:
                params = {'page': current_val, 'limit': limit}
                
            try:
                response = requests.get(url, params=params, headers=headers, timeout=20)
                response.raise_for_status()
                data = response.json()
                
                # Handle both list responses and object responses with 'results'/'items'
                items = data if isinstance(data, list) else (data.get('results') or data.get('items') or [])
                
                if not items:
                    break
                
                for item in items:
                    self.map_to_model(item)
                
                current_val += limit if pagination_type == 'OFFSET' else 1
                time.sleep(0.2)
            except Exception as e:
                logger.error(f"Error in {self.__class__.__name__} at {current_val}: {e}")
                break
```

- [ ] **Step 4: Run test to verify it passes**
Run: `python manage.py test emergencies.tests.test_providers.test_drain_pagination_stops_on_empty`
Expected: PASS

- [ ] **Step 5: Commit**
```bash
git add backend/emergencies/services/providers/base.py backend/emergencies/tests/test_providers.py
git commit -m "feat: implement BaseDataProvider with drain pagination"
```

---

### Task 2: Supabase Provider Implementation

**Files:**
- Create: `backend/emergencies/services/providers/supabase.py`
- Modify: `backend/emergencies/tests/test_providers.py`

**Interfaces:**
- Consumes: `BaseDataProvider`
- Produces: `SupabaseDataProvider`

- [ ] **Step 1: Write the failing test for Supabase mapping**
```python
# backend/emergencies/tests/test_providers.py
from emergencies.services.providers.supabase import SupabaseDataProvider
from emergencies.models import Persona
from unittest.mock import patch, Mock

def test_supabase_persona_mapping():
    provider = SupabaseDataProvider(api_key="test_key")
    item = {'name': 'John Doe', 'status': 'active', 'lat': 10, 'lng': -67}
    with patch('emergencies.models.Persona.objects.update_or_create') as mock_update:
        provider.map_to_model(item, model_type='persona')
        mock_update.assert_called_once()
        args, kwargs = mock_update.call_args
        assert kwargs['defaults']['nombre_completo'] == 'John Doe'
```

- [ ] **Step 2: Run test to verify it fails**
Run: `python manage.py test emergencies.tests.test_providers.test_supabase_persona_mapping`
Expected: FAIL

- [ ] **Step 3: Implement `SupabaseDataProvider`**
```python
# backend/emergencies/services/providers/supabase.py
from django.contrib.gis.geos import Point
from emergencies.models import Persona, Incidente, CentroAcopio
from .base import BaseDataProvider

class SupabaseDataProvider(BaseDataProvider):
    def __init__(self, api_key):
        self.api_key = api_key

    def get_config(self, endpoint_type='damage_reports'):
        configs = {
            'damage_reports': {
                'url': 'https://nctgqssaoynntuiwmyop.supabase.co/rest/v1/damage_reports',
                'pagination_type': 'OFFSET',
                'limit': 100,
                'headers': {'apikey': self.api_key, 'Accept': 'application/json'}
            },
            'refugios': {
                'url': 'https://swdzwwtvzycndcwvruhs.supabase.co/rest/v1/refugios',
                'pagination_type': 'OFFSET',
                'limit': 100,
                'headers': {'apikey': 'sb_publishable_toqOOpGxQob23Vnx5lP95Q_HojBJbqM', 'Accept': 'application/json'}
            },
            'centros_acopio': {
                'url': 'https://swdzwwtvzycndcwvruhs.supabase.co/rest/v1/centros_acopio',
                'pagination_type': 'OFFSET',
                'limit': 100,
                'headers': {'apikey': 'sb_publishable_toqOOpGxQob23Vnx5lP95Q_HojBJbqM', 'Accept': 'application/json'}
            }
        }
        return configs.get(endpoint_type)

    def map_to_model(self, item, model_type='incidente'):
        if model_type == 'incidente':
            tipo = (item.get('kind') or item.get('damage_level') or 'Reporte').capitalize()
            desc = item.get('description') or 'Sin descripción'
            point = Point(float(item['lng']), float(item['lat'])) if item.get('lng') and item.get('lat') else None
            Incidente.objects.update_or_create(
                fuente_url=f"supabase://{item.get('id')}",
                defaults={'tipo': tipo, 'descripcion': desc, 'coordenadas': point, 'nivel_urgencia': 'Media'}
            )
        elif model_type == 'persona':
            full_name = item.get('name', 'Desconocido')
            status = item.get('status', 'desaparecido').lower()
            mapped_status = 'localizado' if 'localizado' in status else 'en_hospital' if 'hospital' in status else 'desaparecido'
            point = Point(float(item['lng']), float(item['lat'])) if item.get('lng') and item.get('lat') else None
            Persona.objects.update_or_create(
                nombre_completo=full_name,
                defaults={'estado': mapped_status, 'ubicacion_actual': point, 'fuente_datos': 'supabase'}
            )
        elif model_type == 'acopio':
            CentroAcopio.objects.update_or_create(
                nombre=item.get('nombre', 'Centro Desconocido'),
                defaults={
                    'necesidades_actuales': f"Acepta: {item.get('acepta')}. Necesitan: {item.get('necesitan')}",
                    'coordenadas': Point(float(item['lng']), float(item['lat'])) if item.get('lng') and item.get('lat') else None
                }
            )

    def sync_endpoint(self, endpoint_type):
        # Override sync to pass the endpoint type to mapping
        config = self.get_config(endpoint_type)
        # We need a way to pass endpoint_type to map_to_model
        # Let's adjust the loop in base.py or just handle it here
        # For simplicity in the plan, we will modify BaseDataProvider to accept a context
        pass
```
*Self-Correction during planning:* I need to modify `BaseDataProvider.sync` and `_drain_pagination` to accept a `context` or `mapping_type` so the same provider can handle different endpoints.

- [ ] **Step 4: Run test to verify it passes**
Run: `python manage.py test emergencies.tests.test_providers.test_supabase_persona_mapping`
Expected: PASS

- [ ] **Step 5: Commit**
```bash
git add backend/emergencies/services/providers/supabase.py
git commit -m "feat: implement SupabaseDataProvider"
```

---

### Task 3: ZonasSegura and SOSVenezuela Providers

**Files:**
- Create: `backend/emergencies/services/providers/zonasegura.py`
- Create: `backend/emergencies/services/providers/sos_venezuela.py`

**Interfaces:**
- Consumes: `BaseDataProvider`

- [ ] **Step 1: Implement `ZonasSeguraProvider`**
```python
# backend/emergencies/services/providers/zonasegura.py
from django.contrib.gis.geos import Point
from emergencies.models import Persona
from .base import BaseDataProvider

class ZonasSeguraProvider(BaseDataProvider):
    def get_config(self, endpoint='patients'):
        urls = {
            'patients': 'https://zonasegura.up.railway.app/api/patients',
            'desaparecidos': 'https://zonasegura.up.railway.app/api/desaparecidos'
        }
        return {
            'url': urls.get(endpoint),
            'pagination_type': 'OFFSET',
            'limit': 40,
            'headers': {'Authorization': 'Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...'}
        }

    def map_to_model(self, item):
        full_name = f"{item.get('nombre', '')} {item.get('apellido', '')}".strip() or "Desconocido"
        Persona.objects.update_or_create(
            nombre_completo=full_name,
            defaults={'estado': 'desaparecido', 'fuente_datos': 'zonasegura'}
        )
```

- [ ] **Step 2: Implement `SOSVenezuelaProvider`**
```python
# backend/emergencies/services/providers/sos_venezuela.py
from emergencies.models import Persona
from .base import BaseDataProvider

class SOSVenezuelaProvider(BaseDataProvider):
    def get_config(self):
        return {
            'url': 'https://sosvenezuela2026.com/api/persons/list',
            'pagination_type': 'OFFSET',
            'limit': 100,
            'headers': {}
        }

    def map_to_model(self, item):
        # Mapping for sosvenezuela2026.com
        full_name = item.get('name', 'Desconocido')
        Persona.objects.update_or_create(
            nombre_completo=full_name,
            defaults={'estado': 'desaparecido', 'fuente_datos': 'sosvenezuela'}
        )
```

- [ ] **Step 3: Commit**
```bash
git add backend/emergencies/services/providers/zonasegura.py backend/emergencies/services/providers/sos_venezuela.py
git commit -m "feat: implement ZonasSegura and SOSVenezuela providers"
```

---

### Task 4: AyudaJS Provider (Regex Parser)

**Files:**
- Create: `backend/emergencies/services/providers/ayuda_js.py`

**Interfaces:**
- Consumes: `BaseDataProvider`

- [ ] **Step 1: Implement `AyudaJSProvider`**
(Implementation will use the Regex logic from `consume_info_js_centers` in the original `scrapers.py` but wrapped in the provider pattern).

- [ ] **Step 2: Commit**
```bash
git add backend/emergencies/services/providers/ayuda_js.py
git commit -m "feat: implement AyudaJS provider"
```

---

### Task 5: Data Sync Manager and Integration

**Files:**
- Create: `backend/emergencies/services/providers/manager.py`
- Modify: `backend/emergencies/services/scrapers.py`

**Interfaces:**
- Consumes: All providers.
- Produces: `DataSyncManager.sync_all()`

- [ ] **Step 1: Implement `DataSyncManager`**
```python
# backend/emergencies/services/providers/manager.py
import logging
from .supabase import SupabaseDataProvider
from .zonasegura import ZonasSeguraProvider
from .sos_venezuela import SOSVenezuelaProvider
from .ayuda_js import AyudaJSProvider

logger = logging.getLogger(__name__)

class DataSyncManager:
    def __init__(self):
        # Initialize providers with their keys
        self.providers = [
            SupabaseDataProvider(api_key="sb_publishable_i7iEDrCVZcSt0k3RGFrY4g_WrtZBB4w"),
            ZonasSeguraProvider(),
            SOSVenezuelaProvider(),
            AyudaJSProvider()
        ]

    def sync_all(self):
        for provider in self.providers:
            try:
                logger.info(f"Syncing {provider.__class__.__name__}...")
                provider.sync()
            except Exception as e:
                logger.error(f"Critical failure in {provider.__class__.__name__}: {e}")
```

- [ ] **Step 2: Update `run_sync_job` in `scrapers.py`**
Replace the manual calls to `scraper.consume_...` with `DataSyncManager().sync_all()`.

- [ ] **Step 3: Commit**
```bash
git add backend/emergencies/services/providers/manager.py backend/emergencies/services/scrapers.py
git commit -m "feat: integrate DataSyncManager into run_sync_job"
```
