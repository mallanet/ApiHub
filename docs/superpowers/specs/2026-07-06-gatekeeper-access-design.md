# Design Spec: Gatekeeper Access Control Layer

## 1. Overview
The Gatekeeper is a security layer implemented as a Django Middleware to control access to the system. It differentiates between administrative access (the Django Admin panel) and consumer access (the API endpoints), applying a strict "deny-by-default" policy for both.

## 2. Objectives
- **Isolate Admin Access:** Ensure only specific, pre-approved IPs can reach the `/admin/` routes, regardless of credentials.
- **Controlled API Access:** Implement a request-approval-expiration workflow for API consumers.
- **Observability:** Capture device and network information for every access attempt.
- **Resilience:** Provide an emergency override for administrative access via environment variables.

## 3. Technical Architecture

### 3.1 Data Models

#### `AdminAllowedIp` (The Admin Vault)
A strict whitelist for administrative access.
- `ip_address` (CharField, unique, db_index=True): The authorized IP.
- `description` (CharField): Label for the IP (e.g., "Home Laptop").
- `added_at` (DateTimeField, auto_now_add=True).

#### `AccesoApi` (The API Gate)
A dynamic tracking system for API consumers.
- `ip_address` (CharField, db_index=True): The requester's IP.
- `user_agent` (TextField): The device/browser identifier.
- `estado` (CharField, choices: `PENDIENTE`, `APROBADO`, `RECHAZADO`).
- `fecha_solicitud` (DateTimeField, auto_now_add=True).
- `fecha_aprobacion` (DateTimeField, null=True, blank=True).
- `fecha_expiracion` (DateTimeField, null=True, blank=True).

### 3.2 The Gatekeeper Middleware Logic

The `GatekeeperMiddleware` will process every incoming request in the following order:

#### Step 1: IP Extraction
- The middleware will resolve the client IP. To handle Docker/Proxy environments, it will check the `X-Forwarded-For` header before falling back to `REMOTE_ADDR`.

#### Step 2: Route Classification
- **If path starts with `/admin/` (Admin Flow):**
    1. Check if the current IP exists in `AdminAllowedIp`.
    2. Check if the current IP matches `os.environ.get('ADMIN_EMERGENCY_IP')`.
    3. If neither is true $ightarrow$ Return `403 Forbidden` (Simple text/HTML).
    4. If true $ightarrow$ Allow request to proceed to Django's standard authentication.

- **If path is any other API route (Consumer Flow):**
    1. Query `AccesoApi` for a record with `ip_address=current_ip`, `estado='APROBADO'`, and `fecha_expiracion > now()`.
    2. **If found:** Allow request to proceed.
    3. **If not found:**
        - Check if a record already exists for this IP.
        - If no record exists $ightarrow$ Create `AccesoApi` entry with status `PENDIENTE` and capture `user_agent`.
        - If record exists but is expired/rejected $ightarrow$ Update status to `PENDIENTE` and refresh `user_agent`.
        - Return `403 Forbidden` as JSON: `{"error": "Access pending approval", "request_id": <id>}`.

### 3.3 Administrative Management
- **Django Admin Integration:** Both models will be registered in the Admin panel.
- **Approval Trigger:** When an `AccesoApi` record is changed to `APROBADO`, the `save()` method will automatically calculate the `fecha_expiracion` based on a configurable setting (e.g., `GATEKEEPER_EXPIRATION_DAYS = 30`).

## 4. Edge Cases & Safety

- **Database Failure:** A setting `GATEKEEPER_FAIL_OPEN = False` will determine if the system blocks all access or allows all access during DB outages.
- **IP Rotation:** Users with dynamic IPs will need to re-request access once their IP changes.
- **Emergency Access:** The `ADMIN_EMERGENCY_IP` environment variable acts as the ultimate fail-safe to prevent administrative lockout.

## 5. Validation Plan

- **Test 1 (Admin Block):** Access `/admin/` from an unauthorized IP $ightarrow$ Expect `403`.
- **Test 2 (Admin Allow):** Add IP to `AdminAllowedIp` $ightarrow$ Expect access to login page.
- **Test 3 (API Block):** Access an API endpoint $ightarrow$ Expect `403` and `PENDIENTE` record creation.
- **Test 4 (API Approval):** Approve request in Admin $ightarrow$ Expect immediate access.
- **Test 5 (API Expiration):** Manually set `fecha_expiracion` to the past $ightarrow$ Expect block.
- **Test 6 (Emergency IP):** Set `ADMIN_EMERGENCY_IP` in `.env` $ightarrow$ Expect access to `/admin/` even if not in table.
