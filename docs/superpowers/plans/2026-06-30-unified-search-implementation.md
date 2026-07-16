# Unified Search Service Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement a high-performance, asynchronous federated search service that aggregates data from 20+ external emergency APIs with normalized output and Redis caching.

**Architecture:** Provider-based pattern. `UnifiedSearchService` orchestrates multiple `BaseSearchProvider` implementations. Results are normalized into a common schema. Massive fetches are cached in Redis and filtered in-memory.

**Tech Stack:** Python 3.10+, Django, Django REST Framework, `aiohttp`, `asyncio`, Redis.

## Global Constraints
- **Asynchrony:** Use `aiohttp` and `asyncio.gather` for all external calls.
- **Resilience:** `return_exceptions=True` in `asyncio.gather`; 10s timeout per request.
- **Normalization:** All results must follow the `NormalizedResult` schema (title, description, location, source_url, category, metadata).
- **Secrets:** All keys must be loaded from `.env`.
- **Caching:** TTL for massive fetches is 10 minutes.

---

## File Mapping
- **Infrastructure:**
    - Modify: `docker-compose.yml` (Add Redis)
    - Modify: `backend/core/settings.py` (Add `CACHES` config)
    - Create: `.env` (Add API Keys)
- **Providers (`backend/emergencies/services/search_providers/`):**
    - Create: `base.py` (Abstract `BaseSearchProvider`)
    - Create: `dynamic_get.py` (`DynamicGetProvider`)
    - Create: `dynamic_post.py` (`DynamicPostProvider`)
    - Create: `supabase.py` (`SupabaseSearchProvider`)
    - Create: `massive_cache.py` (`MassiveCacheProvider`)
    - Create: `mapbox.py` (`MapboxProvider`)
- **Orchestration & API:**
    - Create: `backend/emergencies/services/unified_search.py` (`UnifiedSearchService`)
    - Modify: `backend/emergencies/views.py` (`UnifiedSearchView`)
    - Modify: `backend/emergencies/urls.py` (New endpoint `/search/`)
- **Tests:**
    - Create: `backend/emergencies/tests/test_unified_search.py`

---

## Implementation Tasks

### Task 1: Infrastructure Setup (Redis & Env)

**Files:**
- Modify: `docker-compose.yml`
- Modify: `backend/core/settings.py`
- Modify: `.env`

**Interfaces:**
- Produces: Redis service running and accessible via `django.core.cache`.

- [ ] **Step 1: Update `docker-compose.yml` to include Redis.**
```yaml
services:
  redis:
    image: redis:alpine
    ports:
      - "6379:6379"
```
- [ ] **Step 2: Configure Redis in `backend/core/settings.py`.**
```python
CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": "redis://redis:6379/1",
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
        }
    }
}
```
- [ ] **Step 3: Add API Keys to `.env`.**
Add placeholders for `MAPBOX_TOKEN`, `SUPABASE_KEY_1`, `SUPABASE_KEY_2`, `SUPABASE_KEY_3`.
- [ ] **Step 4: Verify Redis connectivity.**
Run a shell command: `docker-compose exec backend python manage.py shell -c "from django.core.cache import cache; cache.set('test', 'ok'); print(cache.get('test'))"`
- [ ] **Step 5: Commit.**

### Task 2: Base Provider and Normalization Schema

**Files:**
- Create: `backend/emergencies/services/search_providers/base.py`

**Interfaces:**
- Produces: `BaseSearchProvider` abstract class and `NormalizedResult` typed dict.

- [ ] **Step 1: Define `NormalizedResult` as a TypedDict.**
- [ ] **Step 2: Implement `BaseSearchProvider` abstract class with `async search(query: str)`.**
- [ ] **Step 3: Add a helper method `_normalize(self, raw_data, mapping_func)` to the base class.**
- [ ] **Step 4: Commit.**

### Task 3: Dynamic GET Provider (Group 1)

**Files:**
- Create: `backend/emergencies/services/search_providers/dynamic_get.py`
- Test: `backend/emergencies/tests/test_unified_search.py`

**Interfaces:**
- Consumes: `BaseSearchProvider`
- Produces: `DynamicGetProvider` implementation.

- [ ] **Step 1: Implement `DynamicGetProvider` that accepts a list of configurations (url, param_name, category).**
- [ ] **Step 2: Implement the `search` method using `aiohttp`.**
- [ ] **Step 3: Write a test case for a Group 1 API (e.g., Terremoto Venezuela).**
- [ ] **Step 4: Run test to verify it returns normalized results.**
- [ ] **Step 5: Commit.**

### Task 4: Dynamic POST Provider (Group 2)

**Files:**
- Create: `backend/emergencies/services/search_providers/dynamic_post.py`
- Test: `backend/emergencies/tests/test_unified_search.py`

**Interfaces:**
- Consumes: `BaseSearchProvider`
- Produces: `DynamicPostProvider` implementation.

- [ ] **Step 1: Implement `DynamicPostProvider` that accepts configs with payload templates.**
- [ ] **Step 2: Implement the `search` method sending JSON payloads.**
- [ ] **Step 3: Write a test case for a Group 2 API (e.g., Red Ayuda).**
- [ ] **Step 4: Run test to verify it returns normalized results.**
- [ ] **Step 5: Commit.**

### Task 5: Supabase Search Provider (Group 3)

**Files:**
- Create: `backend/emergencies/services/search_providers/supabase.py`
- Test: `backend/emergencies/tests/test_unified_search.py`

**Interfaces:**
- Consumes: `BaseSearchProvider`
- Produces: `SupabaseSearchProvider` implementation.

- [ ] **Step 1: Implement `SupabaseSearchProvider` with API Key management from `.env`.**
- [ ] **Step 2: Implement the `ilike` filter logic for Supabase URLs.**
- [ ] **Step 3: Write a test case for the `pets` endpoint.**
- [ ] **Step 4: Run test to verify it returns normalized results.**
- [ ] **Step 5: Commit.**

### Task 6: Massive Cache Provider (Group 4)

**Files:**
- Create: `backend/emergencies/services/search_providers/massive_cache.py`
- Test: `backend/emergencies/tests/test_unified_search.py`

**Interfaces:**
- Consumes: `BaseSearchProvider`, `django.core.cache`
- Produces: `MassiveCacheProvider` implementation.

- [ ] **Step 1: Implement the Redis check-and-fetch logic.**
- [ ] **Step 2: Implement the in-memory case-insensitive filtering.**
- [ ] **Step 3: Write a test case simulating a massive fetch and a subsequent cached hit.**
- [ ] **Step 4: Run test to verify caching works and filtering is accurate.**
- [ ] **Step 5: Commit.**

### Task 7: Mapbox Provider (Group 6)

**Files:**
- Create: `backend/emergencies/services/search_providers/mapbox.py`
- Test: `backend/emergencies/tests/test_unified_search.py`

**Interfaces:**
- Consumes: `BaseSearchProvider`
- Produces: `MapboxProvider` implementation.

- [ ] **Step 1: Implement `MapboxProvider` using the provided token.**
- [ ] **Step 2: Map Mapbox `FeatureCollection` to `NormalizedResult`.**
- [ ] **Step 3: Write a test case for geocoding a city.**
- [ ] **Step 4: Run test to verify it returns normalized coordinates.**
- [ ] **Step 5: Commit.**

### Task 8: Unified Search Orchestrator

**Files:**
- Create: `backend/emergencies/services/unified_search.py`
- Test: `backend/emergencies/tests/test_unified_search.py`

**Interfaces:**
- Consumes: All Search Providers
- Produces: `UnifiedSearchService.search(query: str) -> dict`

- [ ] **Step 1: Implement `UnifiedSearchService` that instantiates all providers.**
- [ ] **Step 2: Implement the `search` method using `asyncio.gather(..., return_exceptions=True)`.**
- [ ] **Step 3: Implement the Group 5 (Redirects) logic to return constructed URLs.**
- [ ] **Step 4: Write an integration test that calls the service and verifies the consolidated JSON structure.**
- [ ] **Step 5: Commit.**

### Task 9: API View and Endpoints

**Files:**
- Modify: `backend/emergencies/views.py`
- Modify: `backend/emergencies/urls.py`

**Interfaces:**
- Consumes: `UnifiedSearchService`
- Produces: `/api/search/?q=...` endpoint.

- [ ] **Step 1: Create `UnifiedSearchView(APIView)` that calls the service asynchoronously.**
- [ ] **Step 2: Register the endpoint in `urls.py`.**
- [ ] **Step 3: Perform a manual test using `curl` or Postman to verify end-to-end flow.**
- [ ] **Step 4: Commit.**

### Task 10: Final Validation & Cleanup

**Files:**
- `backend/emergencies/tests/test_unified_search.py`

- [ ] **Step 1: Run all tests in the `tests/` directory to ensure no regressions.**
- [ ] **Step 2: Verify Docker logs for any unhandled exceptions during search.**
- [ ] **Step 3: Commit.**
