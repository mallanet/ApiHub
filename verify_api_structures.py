import requests
import json
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

# API Registry
APIS = [
    {"name": "SOS Venezuela Persons", "url": "https://sosvenezuela2026.com/api/persons/list?offset=0&limit=100&estado=seeking_info", "key": None},
    {"name": "Sheet2API Centros Acopio", "url": "https://sheet2api.com/v1/asiBQJjRTh2I/copia-de-centros-de-acopio-terremoto-venezuela", "key": None},
    {"name": "Google Sheet Echo", "url": "https://script.googleusercontent.com/macros/echo?user_content_key=AUkAhnQUAOP6s54uZdqL_iq2TX4TIG29LvRugn8esGOZmVN8OMU2MISZAEBhsyjJoNF6_FHS_JRQSvOAp0l6jOUED0rmdPl-L27xz5tCja8ZqubVMKO8_WSRKOkJGDWYvDE8MaPFYYUYjPxAZJEIEDBA9zz2oTL1N03DF4tpkrSDLduY_0UDMT7k2HIiW0xaAiFl3oiF-6POtSFHK3se2IvO358E35PAFCC4hdto69fLtt9_Q9Q6cKqq4UWlvq51PoZdA-A70Y7pImefPFD91SG2qgC5RFMelW4JDmRVgo7GLob99-jO10WRrVRtRhrm09a6InMk2SKdg295vgS9jmSIMA8e9B49ayo9AKDGOaRn&lib=MtaWsj8JpBpD-D1nnRmXd_NPXvLySHul3", "key": None},
    {"name": "Acopio VE Centros", "url": "https://acopiove.org/api/centros", "key": None},
    {"name": "Supabase Buildings", "url": "https://jckifxsdlnsvbztxydes.supabase.co/rest/v1/buildings?select=id,name,address,city,zone,lat,lng,damage_level,status,main_photo_url,media_urls,last_updated_at,has_missing_persons&order=last_updated_at.desc", "key": "sb_publishable_i7iEDrCVZcSt0k3RGFrY4g_WrtZBB4w"},
    {"name": "Supabase Damage Reports", "url": "https://nctgqssaoynntuiwmyop.supabase.co/rest/v1/damage_reports?select=*&order=created_at.desc", "key": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im5jdGdxc3Nhb3lubnR1aXdteW9wIiwicm9sZSI6ImFub24iLCJpYXQiOjE3ODIzODM4NTgsImV4cCI6MjA5Nzk1OTg1OH0.H9BvDBjDIweIn3X7MRocBXc7nVzrHgvlC9rL2ndGAKI"},
    {"name": "ZonaSegura Mapa Puntos", "url": "https://zonasegura.up.railway.app/api/mapa-puntos", "key": None},
    {"name": "ZonaSegura Patients", "url": "https://zonasegura.up.railway.app/api/patients?offset=0&limit=40&q=&hospital=", "key": None},
    {"name": "ZonaSegura Hospitals", "url": "https://zonasegura.up.railway.app/api/patients/hospitals", "key": None},
    {"name": "ZonaSegura Desaparecidos", "url": "https://zonasegura.up.railway.app/api/desaparecidos?offset=0&limit=60&q=&estado=", "key": None},
    {"name": "VeneConnect JS", "url": "https://www.veneconnect.com/ayuda.js?v=76", "key": None},
    {"name": "Venezuela Reporta Sitios", "url": "https://venezuelareporta.org/api/v1/sitios?limit=5000", "key": None},
    {"name": "Supabase Necesidades", "url": "https://swdzwwtvzycndcwvruhs.supabase.co/rest/v1/necesidades_urgentes?select=*&verificado=eq.true&order=created_at.desc&limit=100", "key": "sb_publishable_toqOOpGxQob23Vnx5lP95Q_HojBJbqM"},
    {"name": "Supabase Refugios", "url": "https://swdzwwtvzycndcwvruhs.supabase.co/rest/v1/refugios?select=*&verificado=eq.true&order=created_at.desc&limit=100", "key": "sb_publishable_toqOOpGxQob23Vnx5lP95Q_HojBJbqM"},
    {"name": "Supabase Centros Acopio", "url": "https://swdzwwtvzycndcwvruhs.supabase.co/rest/v1/centros_acopio?select=id,nombre,ciudad,estado,direccion,contacto,hora,acepta,necesitan,zelle,pago_movil,verificado&verificado=eq.true", "key": "sb_publishable_toqOOpGxQob23Vnx5lP95Q_HojBJbqM"},
    {"name": "Supabase Enlaces Ayuda", "url": "https://swdzwwtvzycndcwvruhs.supabase.co/rest/v1/enlaces_ayuda?select=id,titulo,descripcion,url,categoria,verificado&verificado=eq.true", "key": "sb_publishable_toqOOpGxQob23Vnx5lP95Q_HojBJbqM"},
]

def verify_api(api):
    logger.info(f"Probing {api['name']}...")
    headers = {}
    if api['key']:
        headers['apikey'] = api['key']
        headers['Authorization'] = f"Bearer {api['key']}"

    try:
        response = requests.get(api['url'], headers=headers, timeout=15)
        status_code = response.status_code
        
        if status_code == 200:
            content_type = response.headers.get('Content-Type', '')
            if 'application/javascript' in content_type or api['url'].endswith('.js'):
                return {
                    "status": "✅ 200",
                    "structure": "JS File",
                    "fields": "N/A (Requires Parsing)",
                    "pagination": "None"
                }
            
            try:
                data = response.json()
                
                # Determine if it's a list or a wrapped object
                items = []
                if isinstance(data, list):
                    items = data
                elif isinstance(data, dict):
                    # Common wrapper keys
                    for key in ['results', 'items', 'data', 'puntos', 'sitios', 'patients', 'desaparecidos', 'sitios']:
                        if key in data and isinstance(data[key], list):
                            items = data[key]
                            break
                    if not items and any(isinstance(v, list) for v in data.values()):
                        # Fallback: find first list in dict
                        for v in data.values():
                            if isinstance(v, list):
                                items = v
                                break
                
                if not items:
                    return {
                        "status": "✅ 200",
                        "structure": "JSON Object",
                        "fields": list(data.keys()) if isinstance(data, dict) else "Unknown",
                        "pagination": "Unknown"
                    }
                
                # Extract sample fields from the first item
                first_item = items[0]
                fields = list(first_item.keys()) if isinstance(first_item, dict) else "List of Primitives"
                
                # Detect pagination indicators in response
                pagination = "None"
                if isinstance(data, dict):
                    indicators = ['total', 'offset', 'limit', 'page', 'pages', 'count']
                    found_indicators = [k for k in indicators if k in data]
                    if found_indicators:
                        pagination = f"Detected: {', '.join(found_indicators)}"
                elif 'offset=' in api['url'] or 'page=' in api['url']:
                    pagination = "URL-based (Offset/Page)"

                return {
                    "status": "✅ 200",
                    "structure": "JSON List",
                    "fields": fields,
                    "pagination": pagination
                }
            except json.JSONDecodeError:
                return {"status": "✅ 200", "structure": "Non-JSON", "fields": "N/A", "pagination": "N/A"}
        else:
            return {"status": f"❌ {status_code}", "structure": "Error", "fields": "N/A", "pagination": "N/A"}
            
    except Exception as e:
        logger.error(f"Error probing {api['name']}: {e}")
        return {"status": "❌ Error", "structure": "Connection Failed", "fields": "N/A", "pagination": "N/A"}

def main():
    results = []
    for api in APIS:
        res = verify_api(api)
        results.append({
            "name": api['name'],
            "url": api['url'],
            **res
        })
    
    # Generate Markdown Report
    with open("api_verification_report.md", "w", encoding="utf-8") as f:
        f.write("# API Verification Report\n\n")
        f.write("| Source | Status | Structure | Sample Fields | Pagination |\n")
        f.write("| :--- | :--- | :--- | :--- | :--- |\n")
        for r in results:
            fields_str = ", ".join(r['fields']) if isinstance(r['fields'], list) else r['fields']
            f.write(f"| {r['name']} | {r['status']} | {r['structure']} | `{fields_str}` | {r['pagination']} |\n")
    
    logger.info("Verification complete. Report saved to api_verification_report.md")

if __name__ == "__main__":
    main()
