from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.views import LoginView
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import redirect, render

from .forms import UserProfileForm, UserRegistrationForm
from .models import UserEducation, UserExperience, UserProfile
from jobs.models import JobApplication, Job, SavedJob
from chat.models import ChatThread


class CandidateLoginView(LoginView):
    template_name = 'users/login.html'

    def form_valid(self, form):
        response = super().form_valid(form)
        user = self.request.user
        try:
            user_type = user.profile.user_type
        except UserProfile.DoesNotExist:
            user_type = None

        if user_type == 'candidate':
            messages.success(self.request, f"Welcome back, {user.get_full_name() or user.username}! 🎉")
        return response


def register(request):
    """User registration"""
    
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            username = form.cleaned_data.get('username')
            messages.success(request, f'Account created for {username}! 🎉')
            login(request, user)
            return redirect('jobs:home')
    else:
        form = UserRegistrationForm()
    return render(request, 'users/register.html', {'form': form})


def candidate_list(request):
    """List all candidates"""
    
    candidates = UserProfile.objects.filter(user_type='candidate').select_related('user').order_by('-created_at')
    
    # Search functionality
    search_query = request.GET.get('search')
    if search_query:
        candidates = candidates.filter(
            Q(user__first_name__icontains=search_query) |
            Q(user__last_name__icontains=search_query) |
            Q(user__username__icontains=search_query) |
            Q(skills__icontains=search_query)
        )
    
    # Filter by skills
    skills_filter = request.GET.get('skills')
    if skills_filter:
        candidates = candidates.filter(skills__icontains=skills_filter)
    
    # Filter by location
    location_filter = request.GET.get('location')
    if location_filter:
        candidates = candidates.filter(location__icontains=location_filter)
    
    # Pagination
    paginator = Paginator(candidates, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number) 
    
    context = {
        'page_obj': page_obj,
        'search_query': search_query,
        'selected_skills': skills_filter,
        'selected_location': location_filter,
    }
    return render(request, 'users/candidate_list.html', context)


def candidate_detail(request, pk):
    """Candidate detail view"""
    
    profile = UserProfile.objects.select_related('user').get(pk=pk)
    educations = UserEducation.objects.filter(user=profile.user)
    experiences = UserExperience.objects.filter(user=profile.user)
    
    context = {
        'profile': profile,
        'educations': educations,
        'experiences': experiences,
    }
    return render(request, 'users/candidate_detail.html', context)


@login_required
def profile(request):
    """User dashboard view for candidate or employer"""
    
    # Ensure profile exists
    try:
        profile = request.user.profile
    except UserProfile.DoesNotExist:
        profile = UserProfile.objects.create(user=request.user, user_type='candidate')
    
    if profile.user_type == 'candidate':
        
        # Candidate dashboard
        applications = (
            JobApplication.objects.filter(user=request.user)
            .select_related('job__company__user')
            .order_by('-applied_at')
        )
        saved_jobs = (
            SavedJob.objects.filter(user=request.user)
            .select_related('job__company__user')
            .order_by('-saved_at')[:6]
        )
        stats = {
            'total_applications': applications.count(),
            'pending_applications': applications.filter(status='pending').count(),
            'interviews': applications.filter(status='interview').count(),
            'offers': applications.filter(status='accepted').count(),
            'saved_jobs': saved_jobs.count(),
        }
        chat_threads = (
            ChatThread.objects.filter(participants=request.user)
            .prefetch_related('participants')
            .order_by('-updated_at')[:6]
        )
        context = {
            'profile': profile,
            'applications': applications,
            'saved_jobs': saved_jobs,
            'stats': stats,
            'chat_threads': chat_threads,
            'is_candidate': True,
        }
        return render(request, 'users/candidate_dashboard.html', context)
    
    elif profile.user_type == 'employer':
        # Employer dashboard
        
        company = getattr(request.user, 'company', None)
        posted_jobs = []
        received_applications = JobApplication.objects.none()
        stats = {
            'total_jobs': 0,
            'total_applications': 0,
            'new_applications': 0,
            'interviews': 0,
        }
        if company:
            posted_jobs = (
                company.jobs.all()
                .annotate(
                    application_count=Count('applications'),
                    pending_count=Count('applications', filter=Q(applications__status='pending')),
                )
                .select_related('category', 'location', 'job_type')
                .order_by('-created_at')
            )
            company_applications = JobApplication.objects.filter(job__company=company)
            received_applications = (
                company_applications.select_related('user__profile', 'job')
                .order_by('-applied_at')[:12]
            )
            stats = {
                'total_jobs': posted_jobs.count(),
                'total_applications': company_applications.count(),
                'new_applications': company_applications.filter(status='pending').count(),
                'interviews': company_applications.filter(status='interview').count(),
            }
        chat_threads = (
            ChatThread.objects.filter(participants=request.user)
            .prefetch_related('participants')
            .order_by('-updated_at')[:6]
        )
        context = {
            'profile': profile,
            'company': company,
            'posted_jobs': posted_jobs,
            'received_applications': received_applications,
            'stats': stats,
            'chat_threads': chat_threads,
            'is_candidate': False,
        }
        return render(request, 'users/employer_dashboard.html', context)
    
    else:
        
        # Default fallback
        messages.warning(request, "User type not recognized, showing candidate dashboard.")
        applications = JobApplication.objects.filter(user=request.user).select_related('job')
        saved_jobs = request.user.saved_jobs.select_related('job').all()
        context = {
            'profile': profile,
            'applications': applications,
            'saved_jobs': saved_jobs,
            'is_candidate': True,
        }
        return render(request, 'users/candidate_dashboard.html', context)
  

@login_required
def edit_profile(request):
    """Edit user profile"""
    
    try:
        profile = request.user.profile
    except UserProfile.DoesNotExist:
        profile = UserProfile.objects.create(user=request.user, user_type='candidate')
    
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile has been updated!')
            return redirect('users:profile')
    else:
        form = UserProfileForm(instance=profile)
    
    return render(request, 'users/edit_profile.html', {'form': form})


def logout_view(request):
    """Logout user and redirect to login page"""
    
    logout(request)
    messages.info(request, "You have successfully logged out.")
    return redirect('users:login')


