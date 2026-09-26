"""
ASGI config for emotion_recommendation_system project.
"""
import os
from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'emotion_recommendation_system.settings')
application = get_asgi_application()
