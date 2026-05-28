import os

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    "project.settings"
)

from django.core.asgi import get_asgi_application

# Initialize Django FIRST
django_asgi_app = get_asgi_application()

from channels.routing import ProtocolTypeRouter, URLRouter
from message.middleware import JWTAuthMiddleware
import message.routing

application = ProtocolTypeRouter({
    "http": django_asgi_app,

    "websocket": JWTAuthMiddleware(
        URLRouter(
            message.routing.websocket_urlpatterns
        )
    ),
})