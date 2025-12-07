from django.contrib import admin
from .models import Industry, CompanySize


@admin.register(Industry)
class IndustryAdmin(admin.ModelAdmin):
    list_display = ['name']
    search_fields = ['name']


@admin.register(CompanySize)
class CompanySizeAdmin(admin.ModelAdmin):
    list_display = ['size_range', 'description']
    search_fields = ['size_range']