from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import AccessToken

@database_sync_to_async
def get_user_from_token(raw_token):
    User = get_user_model()
    try:
        token = AccessToken(raw_token)
        return User.objects.get(pk=token['user_id'], is_active=True)
    except (TokenError, KeyError, ValueError, User.DoesNotExist):
        return None

class JwtWebSocketAuthMiddleware:
    """Authenticate with WebSocket subprotocols: taskflow, <JWT access token>."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        protocols = scope.get('subprotocols', [])
        token = protocols[1] if len(protocols) >= 2 and protocols[0] == 'taskflow' else None
        user = await get_user_from_token(token) if token else None
        if user is None:
            await send({'type': 'websocket.close', 'code': 4401})
            return
        scope['user'] = user
        await self.app(scope, receive, send)
