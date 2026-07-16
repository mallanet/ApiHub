# API Data Integration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Integrate 16 external data sources with automatic pagination (drain logic), data cleaning, and synchronization into the Django database.

**Architecture:** Extend the existing `BaseDataProvider` pattern. Use a centralized `DataSyncManager` to orchestrate the synchronization of all providers. Implement a "drain" loop that requests pages until the returned item list is empty.

**Tech Stack:** Python, Django, Requests.

## Global Constraints
- **Pagination:** Must start at offset 0 and continue until the result is `[]`, `null`, or the items list is empty.
- **Database Integrity:** Use `get_or_create` or similar logic to avoid duplicating records based on unique source IDs.
- **Rate Limiting:** Include `time.sleep(0.2)` between requests to avoid being blocked.
- **Validation:** All coordinates must be converted to `PointField` (SRID 4326).

---

## File Mapping
- **Modify:** `backend/emergencies/services/providers/base.py` - Improve pagination logic.
- **Modify:** `backend/emergencies/services/providers/manager.py` - Register all 16 sources.
- **Modify/Create:** `backend/emergencies/services/providers/supabase.py` - Handle multiple Supabase tables with specific keys.
- **Modify/Create:** `backend/emergencies/services/providers/zonasegura.py` - Implement pagination for patients and disappeared.
- **Modify/Create:** `backend/emergencies/services/providers/sos_venezuela.py` - Implement pagination for persons.
- **Modify/Create:** `backend/emergencies/services/providers/venezuela_reporta.py` - Implement pagination for sitios.
- **Modify/Create:** `backend/emergencies/services/providers/veneconnect_js_provider.py` - Implement JS parsing logic.
- **Modify/Create:** `backend/emergencies/services/providers/generic_json.py` - Use for simple APIs (Acopio VE, Sheet2API, etc.).

---

### Task 1: Enhance BaseDataProvider Pagination

**Files:**
- Modify: `backend/emergencies/services/providers/base.py`

**Interfaces:**
- Produces: `_drain_pagination(config, mapping_type)` with robust empty-list detection.

- [ ] **Step 1: Update `_drain_pagination` to handle diverse empty responses**
  Modify the loop to break if `items` is `None` or `len(items) == 0`. Ensure `current_val` increments correctly based on `pagination_type`.
- [ ] **Step 2: Implement a coordinate helper**
  Add a static method `parse_coords(lat, lng)` to `BaseDataProvider` that returns a `Point(lng, lat, srid=4326)` if values are valid, otherwise `None`.
- [ ] **Step 3: Verify with a test script**
  Create a temporary script to ensure `_drain_pagination` would loop correctly given a mock response.
- [ ] **Step 4: Commit**
  `git add backend/emergencies/services/providers/base.py`
  `git commit -m "refactor: enhance BaseDataProvider pagination and coordinate parsing"`

### Task 2: Implement Supabase Multi-Table Provider

**Files:**
- Modify: `backend/emergencies/services/providers/supabase.py`

**Interfaces:**
- Consumes: `BaseDataProvider`
- Produces: `SupabaseProvider.sync(mapping_type)` handling 'buildings', 'damage_reports', 'necesidades', 'refugios', 'centros_acopio'.

- [ ] **Step 1: Update `get_config` to return different URLs/Keys based on `mapping_type`**
  Map `mapping_type` to the corresponding Supabase URL and the specific API key provided in the registry.
- [ ] **Step 2: Implement `map_to_model` for each table**
  - `buildings` -> `Incidente` (using `damage_level` -> `map_urgency`).
  - `damage_reports` -> `Incidente`.
  - `necesidades` -> `Incidente` or `CentroAcopio` (depending on data).
  - `refugios` -> `CentroAcopio`.
  - `centros_acopio` -> `CentroAcopio`.
- [ ] **Step 3: Test sync for one table**
  Run `SupabaseProvider().sync(mapping_type='buildings')` and verify records in DB.
- [ ] **Step 4: Commit**
  `git add backend/emergencies/services/providers/supabase.py`
  `git commit -m "feat: implement multi-table Supabase provider with specific keys"`

### Task 3: Implement Paginated Providers (SOS, ZonaSegura, VenezuelaReporta)

**Files:**
- Modify: `backend/emergencies/services/providers/sos_venezuela.py`
- Modify: `backend/emergencies/services/providers/zonasegura.py`
- Modify: `backend/emergencies/services/providers/venezuela_reporta.py`

**Interfaces:**
- Produces: Providers that correctly use `OFFSET` or `PAGE` pagination.

- [ ] **Step 1: Configure `SOSVenezuelaProvider`**
  Set `pagination_type='OFFSET'`, `limit=100`, and map `display_name` -> `Persona`.
- [ ] **Step 2: Configure `ZonaSeguraProvider`**
  Handle `mapping_type` for 'patients' and 'desaparecidos' using `OFFSET` pagination. Map to `Persona`.
- [ ] **Step 3: Configure `VenezuelaReportaProvider`**
  Set `pagination_type='OFFSET'`, `limit=5000` (or smaller), map to `Incidente`.
- [ ] **Step 4: Verify pagination drain**
  Log the number of items fetched per page to ensure it stops at `[]`.
- [ ] **Step 5: Commit**
  `git add backend/emergencies/services/providers/sos_venezuela.py backend/emergencies/services/providers/zonasegura.py backend/emergencies/services/providers/venezuela_reporta.py`
  `git commit -m "feat: implement paginated providers for SOS, ZonaSegura, and VenezuelaReporta"`

### Task 4: Implement VeneConnect JS Parser

**Files:**
- Modify: `backend/emergencies/services/providers/veneconnect_js_provider.py`

**Interfaces:**
- Produces: Logic to extract data from a `.js` variable assignment.

- [ ] **Step 1: Implement JS content extraction**
  Use regex to find the array assigned to the variable (e.g., `const FOUNDATIONS = [...]`) and `json.loads()` the content.
- [ ] **Step 2: Map extracted data to `CentroAcopio`**
  Parse the foundation objects and map to model fields.
- [ ] **Step 3: Verify parsing with the actual URL**
  Ensure `VeneConnectJSProvider().sync()` successfully extracts and saves data.
- [ ] **Step 4: Commit**
  `git add backend/emergencies/services/providers/veneconnect_js_provider.py`
  `git commit -m "feat: implement JS parsing for VeneConnect provider"`

### Task 5: Integrate Simple APIs via GenericProvider

**Files:**
- Modify: `backend/emergencies/services/providers/generic_json.py`
- Modify: `backend/emergencies/services/providers/manager.py`

**Interfaces:**
- Consumes: `BaseDataProvider`
- Produces: Configuration for Acopio VE, Sheet2API, and others.

- [ ] **Step 1: Create configurations for simple APIs**
  Add settings for `Acopio VE`, `Sheet2API`, and `Google Sheet Echo` (if JSON).
- [ ] **Step 2: Implement mapping logic in `GenericJSONProvider`**
  Use a mapping dictionary to route different source keys to model fields.
- [ ] **Step 3: Register all providers in `DataSyncManager`**
  Ensure all 16 sources are listed in `self.providers`.
- [ ] **Step 4: Commit**
  `git add backend/emergencies/services/providers/generic_json.py backend/emergencies/services/providers/manager.py`
  `git commit -m "feat: integrate all remaining simple APIs and finalize DataSyncManager"`

### Task 6: Final Validation & Full Sync

**Files:**
- Test: `backend/emergencies/sync_test.py` (or new test script)

- [ ] **Step 1: Run `DataSyncManager().run_full_sync()`**
  Execute the full pipeline and monitor logs for errors.
- [ ] **Step 2: Verify database counts**
  Check `Persona`, `Incidente`, and `CentroAcopio` table counts to ensure data was ingested.
- [ ] **Step 3: Validate coordinates**
  Check a few records to ensure `PointField` values are correct and not null where data was available.
- [ ] **Step 4: Final Commit**
  `git commit -m "test: verify full data synchronization pipeline"`
