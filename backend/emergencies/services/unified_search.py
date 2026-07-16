import asyncio
import logging
from typing import List, Dict, Any
from django.conf import settings
from .search_providers.base import BaseSearchProvider, NormalizedResult
from .search_providers.dynamic_get import DynamicGetProvider, map_terremoto_venezuela
from .search_providers.dynamic_post import DynamicPostProvider
from .search_providers.supabase import SupabaseSearchProvider
from .search_providers.massive_cache import MassiveCacheProvider
from .search_providers.mapbox import MapboxProvider
from .search_providers.database import DatabaseSearchProvider
from .search_providers.mappers import map_heridos_venezuela

logger = logging.getLogger(__name__)

class UnifiedSearchService:
    """
    Orchestrates multiple search providers to perform a federated search
    across various emergency data sources.
    """

    def __init__(self):
        # Load tokens from settings/env
        mapbox_token = getattr(settings, 'MAPBOX_TOKEN', None)
        
        # --- GRUPO 0: Local Database Provider ---
        self.db_provider = DatabaseSearchProvider()

        # --- GRUPO 1: Dynamic GET Providers ---
        self.get_providers = [
            DynamicGetProvider([
                {
                    "url": "https://api.terremotovenezuela.app/api/missing",
                    "param_name": "q",
                    "category": "Desaparecidos",
                    "mapper": lambda x: {
                        **map_terremoto_venezuela(x),
                        "result_type": "patient"
                    },
                    "additional_params": {"status": "all", "page": 2, "pageSize": 9}
                },
                {
                    "url": "https://localizadosvenezuela.com/api/v1/localizados",
                    "param_name": "q",
                    "category": "Localizados",
                    "mapper": lambda x: {
                        "title": x.get("nombre", "Persona Localizada"),
                        "description": x.get("descripcion", "Localizada"),
                        "location": x.get("ubicacion", "Desconocida"),
                        "source_url": f"https://localizadosvenezuela.com/persona/{x.get('id')}",
                        "category": "Localizados",
                        "result_type": "patient",
                        "metadata": x
                    },
                    "additional_params": {"page": 1, "limit": 20000}
                },
                {
                    "url": "https://rescate.ventatalk.com/api/buscar",
                    "param_name": "nombre",
                    "category": "Rescate",
                    "mapper": lambda x: {
                        "title": x.get("nombre", "Sujeto"),
                        "description": "Búsqueda de rescate",
                        "location": x.get("ubicacion", "Desconocida"),
                        "source_url": "",
                        "category": "Rescate",
                        "result_type": "patient",
                        "metadata": x
                    }
                },
                {
                    "url": "https://rescate.ventatalk.com/api/pacientes/buscar",
                    "param_name": "nombre",
                    "category": "Pacientes",
                    "mapper": lambda x: {
                        "title": x.get("nombre", "Paciente"),
                        "description": "Búsqueda de paciente",
                        "location": x.get("ubicacion", "Desconocida"),
                        "source_url": "",
                        "category": "Pacientes",
                        "result_type": "patient",
                        "metadata": x
                    }
                },
                {
                    "url": "https://migenteve.com/api/reports",
                    "param_name": "q",
                    "category": "Reportes",
                    "mapper": lambda x: {
                        "title": x.get("title", "Reporte"),
                        "description": x.get("description", ""),
                        "location": x.get("location", "Desconocida"),
                        "source_url": "",
                        "category": "Reportes",
                        "result_type": "patient",
                        "metadata": x
                    },
                    "additional_params": {"status": "perdido", "species": "", "city": "", "zone": "", "page": 1, "limit": 9}
                },
                {
                    "url": "https://api-redh.avapre.com/api/v1/public/person-search",
                    "param_name": "name",
                    "category": "Red H",
                    "mapper": lambda x: {
                        "title": x.get("full_name", "Persona"),
                        "description": "Búsqueda en Red H",
                        "location": x.get("location", "Desconocida"),
                        "source_url": "",
                        "category": "Red H",
                        "result_type": "patient",
                        "metadata": x
                    }
                },
                {
                    "url": "https://buscaenlistasvzla.info/search",
                    "param_name": "q",
                    "category": "Listas Vzla",
                    "mapper": lambda x: {
                        "title": x.get("name", "Resultado"),
                        "description": "Resultado de búsqueda en listas",
                        "location": "Desconocida",
                        "source_url": "",
                        "category": "Listas Vzla",
                        "result_type": "patient",
                        "metadata": x
                    }
                },
                {
                    "url": "https://venezuelatebusca.com/_root.data",
                    "param_name": "query",
                    "category": "Vzla Busca Root",
                    "mapper": lambda x: {
                        "title": x.get("name", "Resultado"),
                        "description": "Búsqueda raíz",
                        "location": "Desconocida",
                        "source_url": "",
                        "category": "Vzla Busca Root",
                        "result_type": "patient",
                        "metadata": x
                    }
                },
                {
                    "url": "https://venezuelatebusca.com/resources.data",
                    "param_name": "query",
                    "category": "Vzla Busca Rec",
                    "mapper": lambda x: {
                        "title": x.get("name", "Recurso"),
                        "description": "Búsqueda de recursos",
                        "location": "Desconocida",
                        "source_url": "",
                        "category": "Vzla Busca Rec",
                        "result_type": "resource",
                        "metadata": x
                    }
                },
                {
                    "url": "https://ingresados-hospitalarios-ve.vercel.app/api/search",
                    "param_name": "q",
                    "category": "Ingresados Hospitalarios",
                    "mapper": lambda x: {
                        "title": f"{x.get('nombre', '')} {x.get('apellido', '')}".strip() or "Paciente",
                        "description": x.get('observaciones', 'Sin observaciones'),
                        "location": x.get('hospital', 'Desconocido'),
                        "source_url": "",
                        "category": "Ingresados Hospitalarios",
                        "result_type": "patient",
                        "metadata": x
                    }
                },
                {
                    "url": "https://heridosvenezuela.com/listado.php",
                    "param_name": "q",
                    "category": "Heridos Venezuela",
                    "mapper": map_heridos_venezuela,
                    "additional_params": {"hospital": ""},
                    "is_html": True
                },
            ])
        ]

        # --- GRUPO 2: Dynamic POST Providers ---
        self.post_providers = [
            DynamicPostProvider([
                {
                    "url": "https://ozuxfepfkvnxkywdsqxy.supabase.co/rest/v1/rpc/buscar_paciente",
                    "payload_template": {"p_term": "{query}"},
                    "category": "Supabase Pacientes",
                    "mapper": lambda x: {
                        "title": x.get("nombre", "Paciente"),
                        "description": x.get("detalle", "Búsqueda de paciente"),
                        "location": x.get("centro", "Desconocida"),
                        "source_url": "",
                        "category": "Pacientes",
                        "result_type": "patient",
                        "metadata": x
                    },
                    "headers": {
                        "apikey": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im96dXhmZXBma3ZueGt5d2RzcXh5Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3ODI0MjI5NTEsImV4cCI6MjA5Nzk5ODk1MX0.YhW0GalGkQZdO2NJTg_01C5XhdMmJ6RbNSNXXC0xG4o"
                    }
                },
                {
                    "url": "https://sos.yummyrides.com/personas",
                    "payload_template": ["{query}", "", "", 20, 0],
                    "category": "Yummy SOS",
                    "mapper": lambda x: {
                        "title": x.get("name", "Persona"),
                        "description": "Sujeto registrado en SOS Yummy",
                        "location": x.get("location", "Desconocida"),
                        "source_url": "",
                        "category": "S.O.S",
                        "result_type": "patient",
                        "metadata": x
                    }
                },
                {
                    "url": "https://redayudavenezuela.com/api/ninos/list",
                    "payload_template": {}, # POST sin body
                    "category": "Red Ayuda Niños",
                    "mapper": lambda x: {
                        "title": x.get("name", "Niño/a"),
                        "description": "Lista de niños",
                        "location": x.get("location", "Hogar"),
                        "source_url": "",
                        "category": "Niños",
                        "result_type": "patient",
                        "metadata": x
                    }
                },
            ])
        ]

        # --- GRUPO 3: Supabase (Lógica combinada) ---
        self.supabase_providers = [
            SupabaseSearchProvider(
                api_key=getattr(settings, 'SUPABASE_PUBLISHABLE_KEY', None),
                project_url="https://qbptipayhehmhhettxbl.supabase.co",
                table="pets",
                column="name",
                category="Mascotas",
                result_type="pet"
            ),
        ]

        # --- GRUPO 4: Massive Cache (Fetch + Memoria) ---
        self.cache_providers = [
            MassiveCacheProvider(
                source_id="localizados_lugares",
                url="https://localizadosvenezuela.com/api/v1/lugares",
                mapping_func=lambda x: {
                    "title": x.get("nombre", "Lugar"),
                    "description": "Lugar de interés",
                    "location": x.get("direccion", "Desconocida"),
                    "source_url": "",
                    "category": "Lugares",
                    "result_type": "location",
                    "metadata": x
                }
            ),
            MassiveCacheProvider(
                source_id="sismo_ayuda_mapa",
                url="https://www.sismoayudave.com/api/mapa",
                mapping_func=lambda x: {
                    "title": x.get("nombre", "Punto de Ayuda"),
                    "description": "Punto mapeado",
                    "location": x.get("direccion", "Desconocida"),
                    "source_url": "",
                    "category": "Sismo Ayuda",
                    "result_type": "location",
                    "metadata": x
                }
            ),
            MassiveCacheProvider(
                source_id="rescate_vercel",
                url="https://rescate-ve.vercel.app/api/external-points",
                mapping_func=lambda x: {
                    "title": x.get("name", "Punto externo"),
                    "description": x.get("ubicacion", "Punto de rescate"),
                    "location": x.get("ubicacion", "Desconocida"),
                    "source_url": "",
                    "category": "Rescate Vercel",
                    "result_type": "location",
                    "metadata": x
                }
            ),
            MassiveCacheProvider(
                source_id="redh_missing",
                url="https://api-redh.avapre.com/api/v1/public/missing-persons?limit=5000&offset=0",
                mapping_func=lambda x: {
                    "title": x.get("full_name", "Persona"),
                    "description": "Persona desaparecida en Red H",
                    "location": x.get("location", "Desconocida"),
                    "source_url": "",
                    "category": "Red H",
                    "result_type": "patient",
                    "metadata": x
                }
            ),

            MassiveCacheProvider(
                source_id="redh_reports",
                url="https://api-redh.avapre.com/api/v1/agent-reports?include_expired=1&limit=10000",
                mapping_func=lambda x: {
                    "title": x.get("full_name", "Agente"),
                    "description": "Report else la la la",
                    "location": x.get("location", "Desconocida"),
                    "source_url": "",
                    "category": "Red H",
                    "result_type": "agent",
                    "metadata": x
                }
            ),
        ]

        # --- GRUPO 5: Redirects (Frontend Redirection) ---
        self.redirect_urls = [
            "https://sos.yummyrides.com/personas?q={query}",
            "https://venezuelareporta.org/buscar?q={query}",
            "https://www.mascotasporvenezuela.com/buscar?q={query}&kind=encontrada",
            "https://www.mascotasporvenezuela.com/buscar?q={query}&kind=rescatada",
            "https://vzlayuda.com/ayudar?buscar={query}",
            "https://vzlayuda.com/necesito?buscar={query}",
        ]

        # --- GRUPO 6: Mapbox Geocoding ---
        self.mapbox_provider = MapboxProvider(token=mapbox_token) if mapbox_token else None

    async def search(self, query: str) -> Dict[str, Any]:
        """
        Perform a federated search across all configured providers.
        """
        if not query:
            return {"results": [], "total": 0, "providers_queried": 0}

        # Prepare all search tasks
        tasks = []
        
        # 1. Local database search
        tasks.append(self.db_provider.search(query))
        
        # 2. Add GET providers
        for p in self.get_providers:
            tasks.append(p.search(query))
        
        # 3. Add POST providers
        for p in self.post_providers:
            tasks.append(p.search(query))
            
        # 4. Add Supabase providers
        for p in self.supabase_providers:
            tasks.append(p.search(query))
            
        # 5. Add Cache providers
        for p in self.cache_providers:
            tasks.append(p.search(query))
            
        # 6. Add Mapbox
        if self.mapbox_provider:
            tasks.append(self.mapbox_provider.search(query))

        # Execute all searches concurrently
        all_results_lists = await asyncio.gather(*tasks, return_exceptions=True)

        # Consolidate results
        final_results = []
        providers_queried = 0

        for i, result_list in enumerate(all_results_lists):
            if isinstance(result_list, Exception):
                logger.error(f"Search provider {i} failed: {result_list}")
                continue
            
            if result_list:
                final_results.extend(result_list)
                providers_queried += 1

        # Handle Group 5 (Redirects)
        redirects = [url.replace("{query}", query) for url in self.redirect_urls]

        return {
            "results": final_results,
            "total": len(final_results),
            "providers_queried": providers_queried,
            "query": query,
            "redirects": redirects
        }
