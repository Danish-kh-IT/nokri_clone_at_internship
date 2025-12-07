from django.db import models
from django.contrib.auth.models import User


class Industry(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    
    class Meta:
        verbose_name_plural = "Industries"
        ordering = ['name']
    
    def __str__(self):
        return self.name


class CompanySize(models.Model):
    size_range = models.CharField(max_length=50)  # e.g., "1-10", "11-50", "51-200", etc.
    description = models.CharField(max_length=100, blank=True)
    
    class Meta:
        ordering = ['size_range']
    
    def __str__(self):
        return self.size_range