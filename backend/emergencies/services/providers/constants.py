# Centralized API Configuration to be used by both Scrapers and Providers
# Format: 'provider_key': { 'type': { 'url': '...', 'params': {...}, 'headers': {...}, 'pagination': 'OFFSET'|'PAGE'|'NONE' } }

API_CONFIG = {
    'sos_venezuela': {
        'default': {
            'url': 'https://sosvenezuela2026.com/api/persons/list',
            'params': {'offset': 0, 'limit': 100, 'estado': 'seeking_info'},
            'headers': {},
            'pagination': 'OFFSET'
        }
    },
    'zonasegura': {
        'patients': {
            'url': 'https://zonasegura.up.railway.app/api/patients',
            'params': {'offset': 0, 'limit': 40, 'q': '', 'hospital': ''},
            'headers': {},
            'pagination': 'OFFSET'
        },
        'desaparecidos': {
            'url': 'https://zonasegura.up.railway.app/api/desaparecidos',
            'params': {'offset': 0, 'limit': 60, 'q': '', 'estado': ''},
            'headers': {},
            'pagination': 'OFFSET'
        },
        'mapa_puntos': {
            'url': 'https://zonasegura.up.railway.app/api/mapa-puntos',
            'params': {},
            'headers': {},
            'pagination': 'NONE'
        },
        'hospitals': {
            'url': 'https://zonasegura.up.railway.app/api/patients/hospitals',
            'params': {},
            'headers': {},
            'pagination': 'NONE'
        }
    },
    'supabase': {
        'buildings': {
            'url': 'https://jckifxsdlnsvbztxydes.supabase.co/rest/v1/buildings',
            'params': {
                'select': 'id,name,address,city,zone,lat,lng,damage_level,status,main_photo_url,media_urls,last_updated_at,has_missing_persons',
                'order': 'last_updated_at.desc'
            },
            'headers': {'apikey': 'sb_publishable_i7iEDrCVZcSt0k3RGFrY4g_WrtZBB4w'},
            'pagination': 'OFFSET'
        },
        'damage_reports': {
            'url': 'https://nctgqssaoynntuiwmyop.supabase.co/rest/v1/damage_reports',
            'params': {'select': '*', 'order': 'created_at.desc'},
            'headers': {'apikey': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im5jdGdxc3Nhb3lubnR1aXdteW9wIiwicm9sZSI6ImFub24iLCJpYXQiOjE3ODIzODM4NTgsImV4cCI6MjA5Nzk1OTg1OH0.H9BvDBjDIweIn3X7MRocBXc7nVzrHgvlC9rL2ndGAKI'},
            'pagination': 'OFFSET'
        },
        'necesidades': {
            'url': 'https://swdzwwtvzycndcwvruhs.supabase.co/rest/v1/necesidades_urgentes',
            'params': {'select': '*', 'verificado': 'eq.true', 'order': 'created_at.desc'},
            'headers': {'apikey': 'sb_publishable_toqOOpGxQob23Vnx5lP95Q_HojBJbqM'},
            'pagination': 'OFFSET'
        },
        'refugios': {
            'url': 'https://swdzwwtvzycndcwvruhs.supabase.co/rest/v1/refugios',
            'params': {'select': '*', 'verificado': 'eq.true', 'order': 'created_at.desc'},
            'headers': {'apikey': 'sb_publishable_toqOOpGxQob23Vnx5lP95Q_HojBJbqM'},
            'pagination': 'OFFSET'
        },
        'centros_acopio': {
            'url': 'https://swdzwwtvzycndcwvruhs.supabase.co/rest/v1/centros_acopio',
            'params': {'select': 'id,nombre,ciudad,estado,direccion,contacto,hora,acepta,necesitan,zelle,pago_movil,verificado', 'verificado': 'eq.true'},
            'headers': {'apikey': 'sb_publishable_toqOOpGxQob23Vnx5lP95Q_HojBJbqM'},
            'pagination': 'OFFSET'
        },
        'enlaces_ayuda': {
            'url': 'https://swdzwwtvzycndcwvruhs.supabase.co/rest/v1/enlaces_ayuda',
            'params': {'select': 'id,titulo,descripcion,url,categoria,verificado', 'verificado': 'eq.true'},
            'headers': {'apikey': 'sb_publishable_toqOOpGxQob23Vnx5lP95Q_HojBJbqM'},
            'pagination': 'OFFSET'
        }
    },
    'venezuela_reporta': {
        'default': {
            'url': 'https://venezuelareporta.org/api/v1/sitios',
            'params': {'limit': 5000},
            'headers': {},
            'pagination': 'NONE'
        }
    },
    'acopio_ve': {
        'default': {
            'url': 'https://acopiove.org/api/centros',
            'params': {},
            'headers': {},
            'pagination': 'NONE'
        }
    },
    'sheet2api': {
        'default': {
            'url': 'https://sheet2api.com/v1/asiBQJjRTh2I/copia-de-centros-de-acopio-terremoto-venezuela',
            'params': {},
            'headers': {},
            'pagination': 'NONE'
        }
    },
    'veneconnect': {
        'default': {
            'url': 'https://www.veneconnect.com/ayuda.js',
            'params': {'v': 76},
            'headers': {},
            'pagination': 'NONE'
        }
    },
    'google_script': {
        'default': {
            'url': 'https://script.googleusercontent.com/macros/echo',
            'params': {'user_content_key': 'AUkAhnQUAOP6s54uZdqL_iq2TX4TIG29LvRugn8esGOZmVN8OMU2MISZAEBhsyjJoNF6_FHS_JRQSvOAp0l6jOUED0rmdPl-L27xz5tCja8ZqubVMKO8_WSRKOkJGDWYvDE8MaPFYYUYjPxAZJEIEDBA9zz2oTL1N03H...'}, # Truncated for brevity, will be full in implementation
            'headers': {},
            'pagination': 'NONE'
        }
    }
}
