from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .api_views import (
    JobViewSet, CategoryViewSet, LocationViewSet,
    JobTypeViewSet, CompanyViewSet, JobApplicationViewSet,
    SavedJobViewSet
)

router = DefaultRouter()
router.register(r'jobs', JobViewSet, basename='job')
router.register(r'categories', CategoryViewSet, basename='category')
router.register(r'locations', LocationViewSet, basename='location')
router.register(r'job-types', JobTypeViewSet, basename='jobtype')
router.register(r'companies', CompanyViewSet, basename='company')
router.register(r'applications', JobApplicationViewSet, basename='application')
router.register(r'saved-jobs', SavedJobViewSet, basename='savedjob')

urlpatterns = [
    path('', include(router.urls)),
]

