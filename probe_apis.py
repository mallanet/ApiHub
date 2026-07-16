import os

import requests
import json

def probe():
    results = {}
    
    # --- Group 1: GET ---
    print("Probing Group 1 (GET)...")
    try:
        r = requests.get("https://api.terremotovenezuela.app/api/missing?status=all&page=2&pageSize=9&q=Pedro", timeout=10)
        results['g1_terremoto'] = {"status": r.status_code, "data": r.json() if r.ok else r.text[:500]}
    except Exception as e:
        results['g1_terremoto'] = {"error": str(e)}

    # --- Group 2: POST ---
    print("Probing Group 2 (POST)...")
    try:
        payload = {"op":"missing_search","term":"Pedro","status":"active","page":0}
        r = requests.post("https://redayudavenezuela.com/api/data", json=payload, timeout=10)
        results['g2_redayuda'] = {"status": r.status_code, "data": r.json() if r.ok else r.text[:500]}
    except Exception as e:
        results['g2_redayuda'] = {"error": str(e)}

    # --- Group 3: Supabase ---
    print("Probing Group 3 (Supabase)...")
    try:
        url = f"https://qbptipayhehmhhettxbl.supabase.co/rest/v1/pets?select=*&order=created_at.desc&offset=0&limit=24&or=%28name.ilike.%25Pedro%25%2Cdescription.ilike.%25Pedro%25%2Clocation.ilike.%25Pedro%25%2Cspecies.ilike.%25Pedro%25%29"
        key = os.environ.get("SUPABASE_PUBLISHABLE_KEY")
        headers = {"apikey": key, "Authorization": f"Bearer {key}"}
        r = requests.get(url, headers=headers, timeout=10)
        results['g3_supabase'] = {"status": r.status_code, "data": r.json() if r.ok else r.text[:500]}
    except Exception as e:
        results['g3_supabase'] = {"error": str(e)}

    # --- Group 4: Massive ---
    print("Probing Group 4 (Massive)...")
    try:
        r = requests.get("https://api-redh.avapre.com/api/v1/public/missing-persons?limit=10&offset=0", timeout=10)
        results['g4_redh'] = {"status": r.status_code, "data": r.json() if r.ok else r.text[:500]}
    except Exception as e:
        results['g4_redh'] = {"error": str(e)}

    # --- Group 6: Mapbox ---
    print("Probing Group 6 (Mapbox)...")
    try:
        mapbox_token = os.environ.get("MAPBOX_TOKEN")
        url = f"https://api.mapbox.com/geocoding/v5/mapbox.places/Caracas.json?access_token={mapbox_token}&autocomplete=true&language=es&limit=6&proximity=-66.9036,10.4806"
        r = requests.get(url, timeout=10)
        results['g6_mapbox'] = {"status": r.status_code, "data": r.json() if r.ok else r.text[:500]}
    except Exception as e:
        results['g6_mapbox'] = {"error": str(e)}

    with open("probe_results.json", "w") as f:
        json.dump(results, f, indent=2)
    print("Probe completed. Results saved to probe_results.json")

if __name__ == "__main__":
    probe()
