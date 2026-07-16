# Design Spec: Integrated Data Source Pagination

## Status
- **Date:** 2026-06-28
- **Status:** Draft / Pending Review
- **Author:** Gemini CLI

## 1. Goal
Implement a scalable, modular system to integrate multiple external data sources (REST APIs, Supabase, JS files) into the `ve_earth` backend. The system must utilize a "drain" pagination strategy to ensure all available records are fetched without relying on hardcoded limits.

## 2. Architecture: Provider Pattern
To avoid a monolithic scraper class, the system will use a **Provider Architecture**. This separates the *mechanism* of fetching data (pagination, HTTP) from the *logic* of mapping that data to the database.

### 2.1 Class Hierarchy
- **`BaseDataProvider` (Abstract Base Class):**
    - Implements the core `sync()` method.
    - Contains the `_drain_pagination()` loop logic.
    - Handles generic `requests` execution with error handling and logging.
    - Defines abstract methods: `map_to_model()` and `get_config()`.
- **Concrete Providers:**
    - `SupabaseDataProvider`: Specialized for Supabase REST API (Auth via `apikey` header).
    - `ZonasSeguraProvider`: Specialized for Railway-hosted API (Auth via JWT).
    - `AyudaJSProvider`: Specialized for parsing non-standard JS files via Regex.
    - `SOSVenezuelaProvider`: Specialized for the `sosvenezuela2026.com` API.
- **`DataSyncManager`:**
    - An orchestrator that registers all providers.
    - Provides a single entry point `sync_all()` to trigger the process for all sources.

## 3. Technical Implementation

### 3.1 Pagination Logic ("The Drain")
The `BaseDataProvider` will implement a loop that handles two pagination styles:
- **OFFSET Mode:** `url?offset={n}&limit={l}`. Increments `n` by `l` each iteration.
- **PAGE Mode:** `url?page={n}&limit={l}`. Increments `n` by `1` each iteration.

**Termination Condition:** The loop terminates when:
- The response is an empty list `[]`.
- The response is `null`.
- The response is an object where the data items list (e.g., `results`, `items`) is empty.

### 3.2 Data Mapping & Persistence
Each provider will implement a mapping layer to transform API JSON into Django Model instances using `update_or_create()` to prevent duplicates.

| Target Model | Source Fields $ightarrow$ Model Fields | Deduplication Key |
| :--- | :--- | :--- |
| **`Persona`** | `nombre` + `apellido` $ightarrow$ `nombre_completo`, `status` $ightarrow$ `estado` | `nombre_completo` |
| **`Incidente`** | `kind`/`damage_level` $ightarrow$ `tipo`, `description` $ightarrow$ `descripcion` | `fuente_url` |
| **`CentroAcopio`** | `nombre` $ightarrow$ `nombre`, `acepta`/`necesitan` $ightarrow$ `necesidades_actuales` | `nombre` |

### 3.3 Authentication Matrix
| Provider | Auth Method | Header / Key |
| :--- | :--- | :--- |
| Supabase | API Key | `apikey: <key>` |
| ZonasSegura | JWT | `Authorization: Bearer <jwt>` |
| Ayuda JS | None | N/A (Regex Parsing) |
| SOS Venezuela | None | N/A |

## 4. Success Criteria
- All records from provided URLs are imported into the DB.
- No duplicate records are created upon repeated syncs.
- The system does not crash when an API returns an unexpected empty response.
- Adding a new data source requires creating only one new class without modifying the core loop.
