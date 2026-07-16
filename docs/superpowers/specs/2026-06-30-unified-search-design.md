# Unified Search Service Design

## 1. Overview
Implementation of a federated search system to centralize emergency data from 20+ external sources. The system must be asynchronous, scalable, and provide normalized results to the frontend.

## 2. Architecture
The system follows a **Provider-based Pattern** to decouple the orchestration logic from the specific API implementation.

### 2.1 Components
- **`UnifiedSearchView` (APIView):** Entry point. Handles request validation and returns the consolidated response.
- **`UnifiedSearchService` (Orchestrator):** Manages the lifecycle of the search. Dispatches queries to registered providers and handles the Group 5 (URL-only) links.
- **Search Providers (`BaseSearchProvider` $ightarrow$ Implementations):**
    - `DynamicGetProvider`: Handles APIs where the query is injected into the URL via GET.
    - `DynamicPostProvider`: Handles APIs requiring JSON payloads via POST.
    - `SupabaseSearchProvider`: Specialized handler for Supabase REST API (Headers + `ilike` filters).
    - `MassiveCacheProvider`: Implements the "Fetch-All $ightarrow$ Cache $ightarrow$ Filter-In-Memory" pattern for large datasets.
    - `MapboxProvider`: Handles geocoding requests.

## 3. Technical Specifications

### 3.1 Asynchronous Execution
- **Engine:** `asyncio` + `aiohttp`.
- **Concurrency:** `asyncio.gather` with `return_exceptions=True` to ensure system resilience if a single provider fails.
- **Timeouts:** Strict 10-second timeout per request to prevent blocking the entire response.

### 3.2 Data Normalization
All providers must map their raw response to the `NormalizedResult` schema:
- `title`: string
- `description`: string
- `location`: string
- `source_url`: string
- `category`: Enum (Desaparecidos, Centros de Acopio, Hospitales, Otros)
- `metadata`: dict (ids, dates, coordinates, photos, status)

### 3.3 Caching Strategy (Redis)
- **Target:** Group 4 (Massive) and Group 3 (Massive Supabase).
- **Logic:** 
    1. Check Redis key `search_cache:{provider_id}`.
    2. If exists: use cached list.
    3. If not: fetch from API $ightarrow$ store in Redis (TTL 10m) $ightarrow$ use list.
- **Filtering:** Case-insensitive in-memory search using `str.lower() in text.lower()`.

### 3.4 Secret Management
- All API Keys and sensitive URLs must be loaded from the `.env` file using `django-environ` or `os.getenv`.

## 4. Data Mapping Groups
- **Group 1 (Dynamic GET):** Query injection in URL.
- **Group 2 (Dynamic POST):** Query injection in JSON Body.
- **Group 3 (Supabase):** API Key headers + `ilike` filters.
- **Group 4 (Massive):** Full fetch $ightarrow$ Cache $ightarrow$ Filter.
- **Group 5 (Redirects):** Direct URL construction (no fetch).
- **Group 6 (Mapbox):** Coordinate lookup.

## 5. Infrastructure Changes
- Update `docker-compose.yml` to include a Redis service.
- Update `settings.py` to configure `CACHES` for Redis.
