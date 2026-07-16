from django.contrib.gis.db import models
from django.contrib.gis.db.models import PointField

class ApiEndpoint(models.Model):
    class AuthMethod(models.TextChoices):
        NONE = 'NONE', 'None'
        SUPABASE = 'SUPABASE', 'Supabase'
        BEARER = 'BEARER', 'Bearer Token'
        API_KEY = 'API_KEY', 'API Key'

    class PaginationType(models.TextChoices):
        NONE = 'NONE', 'None'
        OFFSET = 'OFFSET', 'Offset'
        PAGE = 'PAGE', 'Page'

    class ResponseType(models.TextChoices):
        JSON = 'JSON', 'JSON'
        HTML = 'HTML', 'HTML'
        REDIRECT = 'REDIRECT', 'Redirect'

    provider_key = models.CharField(max_length=100, db_index=True)
    endpoint_key = models.CharField(max_length=100, default='default')
    url = models.URLField()
    http_method = models.CharField(max_length=10, default='GET')
    auth_method = models.CharField(max_length=20, choices=AuthMethod.choices, default=AuthMethod.NONE)
    auth_env_key = models.CharField(max_length=100, blank=True, null=True)
    params_config = models.JSONField(default=dict, blank=True)
    pagination_type = models.CharField(max_length=20, choices=PaginationType.choices, default=PaginationType.NONE)
    response_type = models.CharField(max_length=20, choices=ResponseType.choices, default=ResponseType.JSON)
    field_mapping = models.JSONField(default=dict, blank=True) # { "remote_field": "local_field" }
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ('provider_key', 'endpoint_key')

    def __str__(self):
        return f"{self.provider_key}:{self.endpoint_key} -> {self.url}"

class Incidente(models.Model):

    URGENCY_CHOICES = [
        ('Baja', 'Baja'),
        ('Media', 'Media'),
        ('Alta', 'Alta'),
        ('Critica', 'Crítica'),
    ]
    tipo = models.CharField(max_length=100)
    coordenadas = PointField(srid=4326, null=True, blank=True)
    descripcion = models.TextField()
    nivel_urgencia = models.CharField(max_length=10, choices=URGENCY_CHOICES, default='Media')
    verificado = models.BooleanField(default=False)
    fecha_reporte = models.DateTimeField(auto_now_add=True)
    fuente_url = models.URLField(max_length=500, null=True, blank=True, db_index=True)
    fuente_tipo = models.CharField(max_length=50, null=True, blank=True)

    def __str__(self):
        return f"{self.tipo} - {self.nivel_urgencia}"

class CentroAcopio(models.Model):
    nombre = models.CharField(max_length=200)
    coordenadas = PointField(srid=4326, null=True, blank=True)
    necesidades_actuales = models.TextField(null=True, blank=True)
    insumos_sobrantes = models.TextField(blank=True, null=True)
    ultima_actualizacion = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.nombre

class GrupoApoyo(models.Model):
    nombre_grupo = models.CharField(max_length=200)
    cantidad_personas = models.IntegerField()
    coordenadas_destino = PointField(srid=4326)
    contacto = models.CharField(max_length=100)
    fecha_registro = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nombre_grupo

class Persona(models.Model):
    ESTADO_CHOICES = [
        ('desaparecido', 'Desaparecido'),
        ('en_hospital', 'En Hospital'),
        ('localizado', 'Localizado'),
    ]
    nombre_completo = models.CharField(max_length=255)
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES)
    ubicacion_actual = PointField(srid=4326, null=True, blank=True)
    fuente_datos = models.URLField()
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.nombre_completo} - {self.estado}"

class AdminAllowedIp(models.Model):
    ip_address = models.GenericIPAddressField(unique=True, db_index=True)
    description = models.CharField(max_length=255, blank=True)
    added_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.ip_address} - {self.description}"

class AccesoApi(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = 'PENDIENTE', 'Pendiente'
        APROBADO = 'APROBADO', 'Aprobado'
        RECHAZADO = 'RECHAZADO', 'Rechazado'

    ip_address = models.GenericIPAddressField(db_index=True)
    user_agent = models.TextField()
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.PENDIENTE)
    fecha_solicitud = models.DateTimeField(auto_now_add=True)
    fecha_aprobacion = models.DateTimeField(null=True, blank=True)
    fecha_expiracion = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kwargs):
        from django.utils import timezone
        from datetime import timedelta
        from django.conf import settings

        if self.estado == self.Estado.APROBADO and not self.fecha_aprobacion:
            self.fecha_aprobacion = timezone.now()
            days = getattr(settings, 'GATEKEEPER_EXPIRATION_DAYS', 30)
            self.fecha_expiracion = self.fecha_aprobacion + timedelta(days=days)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.ip_address} - {self.estado}"
