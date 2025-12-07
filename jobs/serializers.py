from rest_framework import serializers
from .models import Job, Category, Location, JobType, Company, JobApplication, SavedJob
from users.models import UserProfile


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name', 'description', 'icon']


class LocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Location
        fields = ['id', 'country', 'state', 'city']


class JobTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobType
        fields = ['id', 'name']


class CompanySerializer(serializers.ModelSerializer):
    user = serializers.StringRelatedField(read_only=True)
    
    class Meta:
        model = Company
        fields = ['id', 'name', 'description', 'logo', 'website', 'email', 
                  'phone', 'address', 'founded_year', 'size', 'industry', 
                  'user', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']


class JobSerializer(serializers.ModelSerializer):
    company = CompanySerializer(read_only=True)
    company_id = serializers.PrimaryKeyRelatedField(
        queryset=Company.objects.all(), 
        source='company', 
        write_only=True
    )
    category = CategorySerializer(read_only=True)
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(), 
        source='category', 
        write_only=True
    )
    location = LocationSerializer(read_only=True)
    location_id = serializers.PrimaryKeyRelatedField(
        queryset=Location.objects.all(), 
        source='location', 
        write_only=True
    )
    job_type = JobTypeSerializer(read_only=True)
    job_type_id = serializers.PrimaryKeyRelatedField(
        queryset=JobType.objects.all(), 
        source='job_type', 
        write_only=True
    )
    applicant_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Job
        fields = ['id', 'title', 'description', 'requirements', 'responsibilities',
                  'benefits', 'company', 'company_id', 'category', 'category_id',
                  'location', 'location_id', 'job_type', 'job_type_id',
                  'salary_min', 'salary_max', 'currency', 'experience_level',
                  'education_level', 'is_active', 'is_featured', 'is_remote',
                  'application_deadline', 'application_email', 'application_url',
                  'created_at', 'updated_at', 'applicant_count']
        read_only_fields = ['created_at', 'updated_at']
    
    def get_applicant_count(self, obj):
        return obj.applications.count()


class JobApplicationSerializer(serializers.ModelSerializer):
    job = JobSerializer(read_only=True)
    job_id = serializers.PrimaryKeyRelatedField(
        queryset=Job.objects.all(), 
        source='job', 
        write_only=True
    )
    applicant = serializers.StringRelatedField(read_only=True)
    
    class Meta:
        model = JobApplication
        fields = ['id', 'job', 'job_id', 'applicant', 'resume', 'cover_letter',
                  'status', 'applied_at']
        read_only_fields = ['applicant', 'applied_at']


class SavedJobSerializer(serializers.ModelSerializer):
    job = JobSerializer(read_only=True)
    job_id = serializers.PrimaryKeyRelatedField(
        queryset=Job.objects.all(), 
        source='job', 
        write_only=True
    )
    user = serializers.StringRelatedField(read_only=True)
    
    class Meta:
        model = SavedJob
        fields = ['id', 'job', 'job_id', 'user', 'saved_at']
        read_only_fields = ['user', 'saved_at']

