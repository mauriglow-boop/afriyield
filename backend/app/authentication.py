from django.core.cache import cache
from django.utils import timezone
from rest_framework.authentication import TokenAuthentication
from rest_framework.exceptions import AuthenticationFailed

# 5 minutes of inactivity before token expires
TOKEN_IDLE_TIMEOUT_SECONDS = 5 * 60

class ExpiringTokenAuthentication(TokenAuthentication):
    """Token authentication that expires after a period of inactivity."""

    def authenticate(self, request):
        # Debug: log incoming request
        auth_header = request.META.get('HTTP_AUTHORIZATION', 'NO_HEADER')
        print(f"[AUTH DEBUG] Incoming request to {request.path}")
        print(f"[AUTH DEBUG] Authorization header: {auth_header}")
        
        auth_result = super().authenticate(request)
        
        if auth_result is None:
            print(f"[AUTH DEBUG] No token found or not a token auth request")
            return None

        user, token = auth_result
        print(f"[AUTH DEBUG] Token authenticated: user={user.username}, token={token.key[:10]}...")
        
        cache_key = f'token_idle_{token.key}'
        last_seen = cache.get(cache_key)
        now = timezone.now()

        if last_seen is not None:
            elapsed = (now - last_seen).total_seconds()
            if elapsed > TOKEN_IDLE_TIMEOUT_SECONDS:
                print(f"[AUTH DEBUG] Token idle timeout exceeded: {elapsed}s > {TOKEN_IDLE_TIMEOUT_SECONDS}s")
                cache.delete(cache_key)
                raise AuthenticationFailed('Session expired due to inactivity. Please sign in again.')

        cache.set(cache_key, now, TOKEN_IDLE_TIMEOUT_SECONDS)
        print(f"[AUTH DEBUG] Token validation successful")
        return (user, token)
