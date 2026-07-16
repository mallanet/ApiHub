from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import IncidenteViewSet, CentroAcopioViewSet, GrupoApoyoViewSet, PersonaViewSet, UnifiedSearchView

router = DefaultRouter()
router.register(r'incidentes', IncidenteViewSet, basename='incidente')
router.register(r'centros-acopio', CentroAcopioViewSet, basename='centroacopio')
router.register(r'grupos-apoyo', GrupoApoyoViewSet, basename='grupoapoyo')
router.register(r'personas', PersonaViewSet, basename='persona')

urlpatterns = [
    path('search/', UnifiedSearchView.as_view(), name='unified-search'),
    path('', include(router.urls)),
]
