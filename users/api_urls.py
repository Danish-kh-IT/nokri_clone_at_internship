from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .api_views import UserProfileViewSet, UserEducationViewSet, UserExperienceViewSet

router = DefaultRouter()
router.register(r'profiles', UserProfileViewSet, basename='profile')
router.register(r'educations', UserEducationViewSet, basename='education')
router.register(r'experiences', UserExperienceViewSet, basename='experience')

urlpatterns = [
    path('', include(router.urls)),
]

