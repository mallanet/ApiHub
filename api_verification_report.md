# API Verification Report

| Source | Status | Structure | Sample Fields | Pagination |
| :--- | :--- | :--- | :--- | :--- |
| SOS Venezuela Persons | ✅ 200 | JSON List | `id, status, cedula_masked, display_name, municipio, parroquia, hospital_name, photo_path, source_date` | URL-based (Offset/Page) |
| Sheet2API Centros Acopio | ✅ 200 | JSON List | `Quién, Dirección, Ciudad , País, Qué reciben, Contacto, Foto, reportado` | None |
| Google Sheet Echo | ✅ 200 | Non-JSON | `N/A` | N/A |
| Acopio VE Centros | ✅ 200 | JSON List | `id, name, address, latitude, longitude, recibe, necesitaAhora, horario, contacto, estado, tipo, responsable, fuente, pais, ciudad, updatedAt` | None |
| Supabase Buildings | ✅ 200 | JSON List | `id, name, address, city, zone, lat, lng, damage_level, status, main_photo_url, media_urls, last_updated_at, has_missing_persons` | None |
| Supabase Damage Reports | ✅ 200 | JSON List | `id, created_at, reporter_name, phone, state, address_description, structure_type, damage_description, photo_urls, status, claimed_by, claimed_at, engineer_notes, source, source_ref, lat, lng` | None |
| ZonaSegura Mapa Puntos | ✅ 200 | JSON List | `source_id, lat, lng, title, subtitle, kind, fuente, first_seen` | None |
| ZonaSegura Patients | ✅ 200 | JSON List | `id, hospital, name, age, sex, cedula, phone, address, observation, added_by, created_at` | Detected: total |
| ZonaSegura Hospitals | ✅ 200 | JSON List | `hospital, n` | None |
| ZonaSegura Desaparecidos | ✅ 200 | JSON List | `source_id, origen, nombre, edad, ubicacion, estado, foto_url, genero, descripcion` | Detected: total |
| VeneConnect JS | ✅ 200 | JS File | `N/A (Requires Parsing)` | None |
| Venezuela Reporta Sitios | ✅ 200 | JSON List | `id, tipo, nombre, lat, lng, municipio, estado_operativo, necesidades, personas_estimadas, nota, frescura, ultimo_reporte_at, reportes, origen` | Detected: total |
| Supabase Necesidades | ✅ 200 | JSON List | `id, estado, ciudad, lugar, direccion, que_necesitan, contacto, verificado, created_at` | None |
| Supabase Refugios | ✅ 200 | JSON List | `id, estado, ciudad, nombre, direccion, contacto, capacidad, acepta, necesitan, verificado, created_at, tipo` | None |
| Supabase Centros Acopio | ✅ 200 | JSON List | `id, nombre, ciudad, estado, direccion, contacto, hora, acepta, necesitan, zelle, pago_movil, verificado` | None |
| Supabase Enlaces Ayuda | ✅ 200 | JSON List | `id, titulo, descripcion, url, categoria, verificado` | None |
