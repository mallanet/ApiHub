# Gatekeeper Access Control Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement a security layer that isolates Django Admin access via a whitelist and manages API access via a request-approval-expiration workflow.

**Architecture:** A custom Django Middleware that intercepts requests, resolves client IPs (handling proxies), and validates access against two separate database models: `AdminAllowedIp` for administrative routes and `AccesoApi` for API consumers.

**Tech Stack:** Django Middleware, PostgreSQL, Environment Variables.

## Global Constraints
- **Admin Access:** Only IPs in `AdminAllowedIp` or matching `ADMIN_EMERGENCY_IP` can access `/admin/`.
- **API Access:** IPs must have an `APROBADO` status in `AccesoApi` with a `fecha_expiracion` in the future.
- **IP Extraction:** Must check `X-Forwarded-For` header first to support Docker/Proxy setups.
- **Fail-Safe:** `GATEKEEPER_FAIL_OPEN` setting determines behavior during DB failures.

---

### Task 1: Configuration Setup

**Files:**
- Modify: `.env`
- Modify: `backend/core/settings.py`

**Interfaces:**
- Produces: `settings.ADMIN_EMERGENCY_IP`, `settings.GATEKEEPER_FAIL_OPEN`, `settings.GATEKEEPER_EXPIRATION_DAYS`

- [ ] **Step 1: Add variables to .env**
  Add the following to `.env`:
  ```env
  ADMIN_EMERGENCY_IP=your_actual_local_ip
  GATEKEEPER_FAIL_OPEN=False
  GATEKEEPER_EXPIRATION_DAYS=30
  ```

- [ ] **Step 2: Map variables in settings.py**
  Add these to `backend/core/settings.py`:
  ```python
  ADMIN_EMERGENCY_IP = os.environ.get('ADMIN_EMERGENCY_IP')
  GATEKEEPER_FAIL_OPEN = os.environ.get('GATEKEEPER_FAIL_OPEN', 'False').lower() == 'true'
  GATEKEEPER_EXPIRATION_DAYS = int(os.environ.get('GATEKEEPER_EXPIRATION_DAYS', 30))
  ```

- [ ] **Step 3: Commit**
  ```bash
  git add .env backend/core/settings.py
  git commit -m "config: add gatekeeper settings"
  ```

---

### Task 2: Data Models Implementation

**Files:**
- Modify: `backend/emergencies/models.py`

**Interfaces:**
- Produces: `AdminAllowedIp` model, `AccesoApi` model

- [ ] **Step 1: Implement AdminAllowedIp model**
  Add to `backend/emergencies/models.py`:
  ```python
  class AdminAllowedIp(models.Model):
      ip_address = models.GenericIPAddressField(unique=True, db_index=True)
      description = models.CharField(max_length=255, blank=True)
      added_at = models.DateTimeField(auto_now_add=True)

      def __str__(self):
          return f"{self.ip_address} - {self.description}"
  ```

- [ ] **Step 2: Implement AccesoApi model**
  Add to `backend/emergencies/models.py`:
  ```python
  from django.utils import timezone
  from datetime import timedelta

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
          if self.estado == self.Estado.APROBADO and not self.fecha_aprobacion:
              self.fecha_aprobacion = timezone.now()
              from django.conf import settings
              days = getattr(settings, 'GATEKEEPER_EXPIRATION_DAYS', 30)
              self.fecha_expiracion = self.fecha_aprobacion + timedelta(days=days)
          super().save(*args, **kwargs)

      def __str__(self):
          return f"{self.ip_address} - {self.estado}"
  ```

- [ ] **Step 3: Run migrations**
  ```bash
  docker compose exec web python manage.py makemigrations
  docker compose exec web python manage.py migrate
  ```

- [ ] **Step 4: Commit**
  ```bash
  git add backend/emergencies/models.py
  git commit -m "models: add AdminAllowedIp and AccesoApi"
  ```

---

### Task 3: Admin Panel Integration

**Files:**
- Modify: `backend/emergencies/admin.py`

**Interfaces:**
- Consumes: `AdminAllowedIp`, `AccesoApi`

- [ ] **Step 1: Register models in admin.py**
  Add to `backend/emergencies/admin.py`:
  ```python
  from django.contrib import admin
  from .models import AdminAllowedIp, AccesoApi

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
  ```

- [ ] **Step 2: Commit**
  ```bash
  git add backend/emergencies/admin.py
  git commit -m "admin: register gatekeeper models"
  ```

---

### Task 4: Gatekeeper Middleware Implementation

**Files:**
- Create: `backend/core/middleware/gatekeeper.py`

**Interfaces:**
- Consumes: `settings.ADMIN_EMERGENCY_IP`, `settings.GATEKEEPER_FAIL_OPEN`, `AdminAllowedIp`, `AccesoApi`
- Produces: `GatekeeperMiddleware` class

- [ ] **Step 1: Implement IP resolution and Middleware**
  Create `backend/core/middleware/gatekeeper.py`:
  ```python
  import os
  from django.http import HttpResponseForbidden, JsonResponse
  from django.conf import settings
  from django.utils import timezone
  from emergencies.models import AdminAllowedIp, AccesoApi
  import logging

  logger = logging.getLogger(__name__)

  class GatekeeperMiddleware:
      def __init__(self, get_response):
          self.get_response = get_response

      def get_client_ip(self, request):
          x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
          if x_forwarded_for:
              return x_forwarded_for.split(',')[0].strip()
          return request.META.get('REMOTE_ADDR')

      def __call__(self, request):
          ip = self.get_client_ip(request)
          path = request.path

          try:
              # 1. ADMIN FLOW
              if path.startswith('/admin/'):
                  is_allowed_ip = AdminAllowedIp.objects.filter(ip_address=ip).exists()
                  is_emergency_ip = (ip == settings.ADMIN_EMERGENCY_IP)
                  
                  if not (is_allowed_ip or is_emergency_ip):
                      return HttpResponseForbidden("Access to Admin is restricted to authorized IPs.")
                  return self.get_response(request)

              # 2. API/CONSUMER FLOW
              # Check for active approval
              active_access = AccesoApi.objects.filter(
                  ip_address=ip, 
                  estado=AccesoApi.Estado.APROBADO, 
                  fecha_expiracion__gt=timezone.now()
              ).exists()

              if active_access:
                  return self.get_response(request)

              # Handle pending/expired request
              access_record, created = AccesoApi.objects.update_or_create(
                  ip_address=ip,
                  defaults={
                      'estado': AccesoApi.Estado.PENDIENTE,
                      'user_agent': request.META.get('HTTP_USER_AGENT', 'Unknown')
                  }
              )
              
              return JsonResponse(
                  {"error": "Access pending approval", "request_id": access_record.id}, 
                  status=403
              )

          except Exception as e:
              logger.error(f"Gatekeeper error: {e}")
              if settings.GATEKEEPER_FAIL_OPEN:
                  return self.get_response(request)
              return HttpResponseForbidden("Security system error. Access denied.")

  ```

- [ ] **Step 2: Commit**
  ```bash
  git add backend/core/middleware/gatekeeper.py
  git commit -m "feat: implement GatekeeperMiddleware"
  ```

---

### Task 5: Middleware Integration

**Files:**
- Modify: `backend/core/settings.py`

**Interfaces:**
- Consumes: `GatekeeperMiddleware`

- [ ] **Step 1: Add middleware to settings.py**
  Add `backend.core.middleware.gatekeeper.GatekeeperMiddleware` to the `MIDDLEWARE` list. It should be placed after `AuthenticationMiddleware` but before any business logic middleware.
  ```python
  MIDDLEWARE = [
      # ... other middleware ...
      'django.contrib.auth.middleware.AuthenticationMiddleware',
      'backend.core.middleware.gatekeeper.GatekeeperMiddleware',
      # ...
  ]
  ```

- [ ] **Step 2: Commit**
  ```bash
  git add backend/core/settings.py
  git commit -m "feat: activate gatekeeper middleware"
  ```

---

### Task 6: Verification Tests

**Files:**
- Create: `backend/emergencies/tests/test_gatekeeper.py`

**Interfaces:**
- Consumes: `GatekeeperMiddleware`, `AdminAllowedIp`, `AccesoApi`

- [ ] **Step 1: Implement test suite**
  Create `backend/emergencies/tests/test_gatekeeper.py` implementing the 6 tests from the spec (Admin block, Admin allow, API block, API approval, API expiration, Emergency IP) using Django's `RequestFactory`.

- [ ] **Step 2: Run tests**
  ```bash
  docker compose exec web python manage.py test emergencies.tests.test_gatekeeper
  ```

- [ ] **Step 3: Commit**
  ```bash
  git add backend/emergencies/tests/test_gatekeeper.py
  git commit -m "test: add gatekeeper verification tests"
  ```
