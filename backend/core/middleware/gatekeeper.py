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
            if path.startswith('/admin'):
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
