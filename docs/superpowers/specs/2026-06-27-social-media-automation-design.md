# Design Spec: Social Media Automation (X, TikTok, Instagram)
Date: 2026-06-27
Status: Draft
Author: Gemini CLI

## 1. Objective
Implement an automated pipeline to extract relevant emergency information (shelters, missing persons, damage) from X, TikTok, and Instagram, transform it into structured data using AI and Geocoding, and display it as `Incidente` points on the emergency map.

## 2. High-Level Architecture
The system follows a linear pipeline executed every hour via a background sync job.

`RapidAPI (Extraction)` $ightarrow$ `LLM (Cognitive Processing)` $ightarrow$ `OSM/Nominatim (Geocoding)` $ightarrow$ `PostgreSQL (Persistence)`

### 2.1. Extraction Layer (RapidAPI)
- **Source:** Third-party scrapers via RapidAPI.
- **Keywords:** `acopio`, `terremoto`, `la guaira`.
- **Time Window:** Last 16 hours of posts.
- **Output:** Raw post text, author, timestamp, and original URL.

### 2.2. Cognitive Processing Layer (IA)
A Lightweight LLM processes each raw post to extract:
- **Category:** Mapping to `Incidente.tipo` (e.g., "Centro de Acopio", "Daño Estructural").
- **Clean Address:** A normalized address string for geocoding.
- **Urgency:** Mapping to `Incidente.nivel_urgencia` (Baja, Media, Alta, Critica).
- **Confidence Score:** 0-100% confidence in the extraction.
- **Summary:** A concise description of the incident.

### 2.3. Geocoding Layer (OSM/Nominatim)
- **Input:** Clean Address from IA.
- **Output:** `Point(lng, lat)`.
- **Fallback:** If an exact address is not found, the system falls back to the city center of the mentioned locality.

### 2.4. Persistence Layer (Database)
- **Model:** `Incidente`
- **New Fields:**
    - `fuente_url` (URLField): Link to the original post for embedded viewing.
    - `fuente_tipo` (CharField): Origin network (X, TikTok, Instagram).
- **Deduplication:** `fuente_url` is used as a unique identifier to prevent duplicate points for the same post.

## 3. Detailed Logic & Constraints

### 3.1. Confidence-Based Visibility
- **Confidence > 70%:** Marked as `verificado = True`.
- **Confidence 40% - 70%:** Marked as `verificado = False` (Visualized as "Unverified" on map).
- **Confidence < 40%:** Post is discarded.

### 3.2. TikTok Embedding Strategy
- The system stores the TikTok URL.
- The frontend will implement a dynamic embed using TikTok's OEmbed API or SDK, ensuring that Lives and updated videos are reflected in real-time.

### 3.3. Cost & Performance Control
- **Caching:** Results for identical keywords are cached for 30 minutes.
- **Batching:** Limit of X posts per network per execution to manage API costs.
- **Asynchronous Execution:** The pipeline runs within the `run_sync_job` but can be moved to a Celery task if latency increases.

## 4. Success Criteria
- [ ] Successful extraction of posts from 3 platforms.
- [ ] Correct categorization of incidents via AI.
- [ ] Accurate placement of points on the map via geocoding.
- [ ] Functional embedded videos/posts in the frontend.
- [ ] No duplicate incidents for the same source URL.
