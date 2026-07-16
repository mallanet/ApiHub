from django.db import models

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
