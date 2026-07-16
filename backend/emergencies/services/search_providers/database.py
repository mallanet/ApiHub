import logging
from typing import List, Dict, Any
from django.db.models import Q
from emergencies.models import Persona, Incidente, CentroAcopio
from .base import BaseSearchProvider, NormalizedResult

logger = logging.getLogger(__name__)

class DatabaseSearchProvider(BaseSearchProvider):
    """
    Search provider that queries the local database for multiple emergency-related models.
    """

    async def search(self, query: str) -> List[NormalizedResult]:
        """
        Performs a search across Persona, Incidente, and CentroAcopio models.
        """
        results = []
        
        # 1. Search in Persona (Missing Persons / Localized)
        try:
            personas = Persona.objects.filter(
                Q(nombre_completo__icontains=query)
            ).distinct()
            
            for p in personas:
                location_str = "Desconocida"
                if p.ubicacion_actual:
                    location_str = f"{p.ubicacion_actual.lat}, {p.ubicacion_actual.lng}"
                
                results.append({
                    "title": p.nombre_completo,
                    "description": f"Estado: {p.estado}",
                    "location": location_str,
                    "source_url": p.fuente_datos,
                    "category": "Persona",
                    "metadata": {
                        "estado": p.estado,
                        "updated": str(p.fecha_actualizacion)
                    }
                })
        except Exception as e:
            logger.error(f"Database search failed for Persona: {e}")

        # 2. Search in Incidente (Emergency Events)
        try:
            incidents = Incidente.objects.filter(
                Q(descripcion__icontains=query) | Q(tipo__icontains=query)
            ).distinct()
            
            for inc in incidents:
                location_str = "Desconocida"
                if inc.coordenadas:
                    location_str = f"{inc.coordenadas.lat}, {inc.coordenadas.lng}"
                
                results.append({
                    "title": inc.tipo or "Incidente",
                    "description": inc.descripcion or "Sin descripción",
                    "location": location_str,
                    "source_url": inc.fuente_url,
                    "category": inc.fuente_tipo or "General",
                    "metadata": {
                        "urgency": inc.nivel_urgencia,
                        "verified": inc.verificado
                    }
                })
        except Exception as e:
            logger.error(f"Database search failed for Incidente: {e}")

        # 3. Search in CentroAcopio (Support Centers)
        try:
            centers = CentroAcopio.objects.filter(
                Q(nombre__icontains=query) | Q(necesidades_actuales__icontains=query)
            ).distinct()
            
            for c in centers:
                location_str = "Desconocida"
                if c.coordenadas:
                    location_str = f"{c.coordenadas.lat}, {c.coordenadas.lng}"
                
                results.append({
                    "title": c.nombre,
                    "description": "Centro de Acopio",
                    "location": location_str,
                    "source_url": "",
                    "category": "Acopio",
                    "metadata": {
                        "needs": c.necesidades_actuales
                    }
                })
        except Exception as e:
            logger.error(f"Database search failed for CentroAcopio: {e}")

        return results
