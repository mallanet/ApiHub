from rest_framework import viewsets
from rest_framework.views import APIView
from rest_framework.response import Response
from .models import Incidente, CentroAcopio, GrupoApoyo, Persona
from .serializers import IncidenteSerializer, CentroAcopioSerializer, GrupoApoyoSerializer, PersonaSerializer
from .services.unified_search import UnifiedSearchService
import asyncio

class IncidenteViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Incidente.objects.all()
    serializer_class = IncidenteSerializer

class CentroAcopioViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = CentroAcopio.objects.all()
    serializer_class = CentroAcopioSerializer

class GrupoApoyoViewSet(viewsets.ModelViewSet):
    queryset = GrupoApoyo.objects.all()
    serializer_class = GrupoApoyoSerializer

class PersonaViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Persona.objects.all()
    serializer_class = PersonaSerializer

class UnifiedSearchView(APIView):
    """
    API View to perform a federated search across multiple emergency data sources.
    """
    def get(self, request):
        query = request.query_params.get('q', '')
        if not query:
            return Response({"error": "Query parameter 'q' is required"}, status=400)
        
        # Since Django views are typically synchronous, we run the async service in a loop
        service = UnifiedSearchService()
        try:
            results = asyncio.run(service.search(query))
            return Response(results)
        except Exception as e:
            return Response({"error": str(e)}, status=500)
