"""Expose the Django ASGI application under the name ``app`` for ASGI servers."""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = get_asgi_application()
application = app