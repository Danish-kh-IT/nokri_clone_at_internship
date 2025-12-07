from rest_framework import serializers
from django.contrib.auth.models import User
from .models import UserProfile, UserEducation, UserExperience


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'date_joined']
        read_only_fields = ['date_joined']


class UserEducationSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserEducation
        fields = ['id', 'institution', 'degree', 'field_of_study', 'start_date',
                  'end_date', 'is_current', 'description']
    
    def validate(self, data):
        if data.get('end_date') and data.get('start_date'):
            if data['end_date'] < data['start_date']:
                raise serializers.ValidationError("End date must be after start date")
        return data


class UserExperienceSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserExperience
        fields = ['id', 'company', 'position', 'start_date', 'end_date',
                  'is_current', 'description', 'location']
    
    def validate(self, data):
        if data.get('end_date') and data.get('start_date'):
            if data['end_date'] < data['start_date']:
                raise serializers.ValidationError("End date must be after start date")
        return data


class UserProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    educations = UserEducationSerializer(many=True, read_only=True)
    experiences = UserExperienceSerializer(many=True, read_only=True)
    skills_list = serializers.ReadOnlyField()
    
    class Meta:
        model = UserProfile
        fields = ['id', 'user', 'user_type', 'phone', 'profile_picture', 'bio',
                  'skills', 'skills_list', 'experience_years', 'education',
                  'portfolio_url', 'linkedin_url', 'github_url', 'location',
                  'is_verified', 'created_at', 'updated_at', 'educations', 'experiences']
        read_only_fields = ['created_at', 'updated_at']


class UserProfileCreateSerializer(serializers.ModelSerializer):
    username = serializers.CharField(write_only=True)
    email = serializers.EmailField(write_only=True)
    password = serializers.CharField(write_only=True, style={'input_type': 'password'})
    first_name = serializers.CharField(write_only=True, required=False)
    last_name = serializers.CharField(write_only=True, required=False)
    
    class Meta:
        model = UserProfile
        fields = ['username', 'email', 'password', 'first_name', 'last_name',
                  'user_type', 'phone', 'bio', 'skills', 'location']
    
    def create(self, validated_data):
        user_data = {
            'username': validated_data.pop('username'),
            'email': validated_data.pop('email'),
            'password': validated_data.pop('password'),
        }
        if 'first_name' in validated_data:
            user_data['first_name'] = validated_data.pop('first_name')
        if 'last_name' in validated_data:
            user_data['last_name'] = validated_data.pop('last_name')
        
        user = User.objects.create_user(**user_data)
        profile = UserProfile.objects.create(user=user, **validated_data)
        return profile

