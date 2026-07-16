from django.contrib import admin
from django.utils.html import format_html
from .models import Persona, Incidente, CentroAcopio, GrupoApoyo, AdminAllowedIp, AccesoApi, ApiEndpoint

@admin.register(Persona)
class PersonaAdmin(admin.ModelAdmin):
    list_display = ('nombre_completo', 'estado', 'get_fuente_link')
    list_filter = ('estado',)
    search_fields = ('nombre_completo',)

    def get_fuente_link(self, obj):
        if obj.fuente_datos:
            return format_html('<a href="{}" target="_blank">Ver Fuente</a>', obj.fuente_datos)
        return "Sin fuente"
    get_fuente_link.short_description = 'Enlace Fuente'

@admin.register(Incidente)
class IncidenteAdmin(admin.ModelAdmin):
    list_display = ('tipo', 'nivel_urgencia', 'fuente_tipo', 'get_fuente_link', 'fecha_reporte')
    list_filter = ('tipo', 'nivel_urgencia', 'verificado', 'fuente_tipo')
    search_fields = ('descripcion', 'tipo')

    def get_fuente_link(self, obj):
        if obj.fuente_url:
            return format_html('<a href="{}" target="_blank">Ver Post</a>', obj.fuente_url)
        return "Sin enlace"
    get_fuente_link.short_description = 'Enlace al Post'

@admin.register(CentroAcopio)
class CentroAcopioAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'ultima_actualizacion')
    search_fields = ('nombre',)

@admin.register(GrupoApoyo)
class GrupoApoyoAdmin(admin.ModelAdmin):
    list_display = ('nombre_grupo', 'cantidad_personas', 'contacto', 'fecha_registro')
    search_fields = ('nombre_grupo', 'contacto')

@admin.register(AdminAllowedIp)
class AdminAllowedIpAdmin(admin.ModelAdmin):
    list_display = ('ip_address', 'description', 'added_at')
    search_fields = ('ip_address',)

@admin.register(AccesoApi)
class AccesoApiAdmin(admin.ModelAdmin):
    list_display = ('ip_address', 'estado', 'fecha_solicitud', 'fecha_expiracion')
    list_filter = ('estado',)
    search_fields = ('ip_address',)
    readonly_fields = ('fecha_solicitud', 'fecha_aprobacion', 'fecha_expiracion')

@admin.register(ApiEndpoint)
class ApiEndpointAdmin(admin.ModelAdmin):
    list_display = ('provider_key', 'endpoint_key', 'url', 'is_active', 'get_url_link')
    list_filter = ('provider_key', 'is_active', 'auth_method', 'response_type')
    search_fields = ('provider_key', 'endpoint_key', 'url')

    def get_url_link(self, obj):
        return format_html('<a href="{}" target="_blank">Abrir URL</a>', obj.url)
    get_url_link.short_description = 'Enlace'
