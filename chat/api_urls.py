from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .api_views import ChatThreadViewSet, MessageViewSet

router = DefaultRouter()
router.register(r'threads', ChatThreadViewSet, basename='thread')
router.register(r'messages', MessageViewSet, basename='message')

urlpatterns = [
    path('', include(router.urls)),
]

