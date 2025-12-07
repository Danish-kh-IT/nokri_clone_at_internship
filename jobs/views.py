from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from .models import Job, Category, Location, JobType, Company, JobApplication, SavedJob
from users.decorators import candidate_required
from users.models import UserProfile
from chat.models import ChatThread

# ---------------- Home & Job Listings ---------------- #
def home(request):
    """Homepage with featured jobs and categories"""
    featured_jobs = Job.objects.filter(
        is_active=True, 
        is_featured__in=['featured', 'spotlight', 'urgent']
    ).select_related('company', 'category', 'location')[:6]

    recent_jobs = Job.objects.filter(is_active=True).select_related(
        'company', 'category', 'location'
    ).order_by('-created_at')[:8]

    categories = Category.objects.all()[:8]
    chat_threads_data = []
    chat_messages_map = {}
    active_thread_id = None
    if request.user.is_authenticated:
        threads = (
            ChatThread.objects.filter(participants=request.user)
            .prefetch_related('participants', 'messages__sender')
            .order_by('-updated_at')
        )
        for thread in threads:
            try:
                other_user = thread.other_participant(request.user)
            except Exception:
                continue
            chat_threads_data.append({
                'id': thread.id,
                'display_name': other_user.get_full_name() or other_user.username,
                'username': other_user.username,
                'updated_at': thread.updated_at.isoformat(),
            })
            messages = thread.messages.all().order_by('-created_at')[:50]
            chat_messages_map[str(thread.id)] = [
                {
                    'id': message.id,
                    'content': message.content,
                    'created_at': message.created_at.isoformat(),
                    'sender_username': message.sender.username,
                    'is_self': message.sender_id == request.user.id,
                }
                for message in reversed(list(messages))
            ]
            if active_thread_id is None:
                active_thread_id = thread.id

    context = {
        'featured_jobs': featured_jobs,
        'recent_jobs': recent_jobs,
        'categories': categories,
        'chat_threads': chat_threads_data,
        'chat_messages_map': chat_messages_map,
        'chat_active_thread_id': active_thread_id,
    }
    return render(request, 'jobs/home.html', context)


def job_list(request):
    """List all jobs with search and filtering"""
    jobs = Job.objects.filter(is_active=True).select_related(
        'company', 'category', 'location', 'job_type'
    )

    search_query = request.GET.get('search')
    if search_query:
        jobs = jobs.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(company__name__icontains=search_query)
        )

    category = request.GET.get('category')
    if category:
        jobs = jobs.filter(category__name=category)

    location = request.GET.get('location')
    if location:
        jobs = jobs.filter(location__city__icontains=location)

    job_type = request.GET.get('job_type')
    if job_type:
        jobs = jobs.filter(job_type__name=job_type)

    salary_min = request.GET.get('salary_min')
    if salary_min:
        jobs = jobs.filter(salary_min__gte=salary_min)

    paginator = Paginator(jobs.order_by('-created_at'), 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'categories': Category.objects.all(),
        'locations': Location.objects.all(),
        'job_types': JobType.objects.all(),
        'search_query': search_query,
        'selected_category': category,
        'selected_location': location,
        'selected_job_type': job_type,
        'selected_salary_min': salary_min,
    }
    return render(request, 'jobs/job_list.html', context)


def job_detail(request, pk):
    """Job detail view"""
    job = get_object_or_404(Job, pk=pk, is_active=True)

    has_applied = False
    is_saved = False
    applications_qs = job.applications.all()
    applicant_counts = {
        'total': applications_qs.count(),
        'pending': applications_qs.filter(status='pending').count(),
    }
    if request.user.is_authenticated:
        has_applied = JobApplication.objects.filter(job=job, user=request.user).exists()
        is_saved = SavedJob.objects.filter(job=job, user=request.user).exists()

    related_jobs = Job.objects.filter(category=job.category, is_active=True).exclude(pk=job.pk)[:4]

    context = {
        'job': job,
        'has_applied': has_applied,
        'is_saved': is_saved,
        'related_jobs': related_jobs,
        'applicant_counts': applicant_counts,
    }
    return render(request, 'jobs/job_detail.html', context)


# ---------------- Candidate-only Apply ---------------- #
@login_required
@candidate_required
def apply_job(request, pk):
    """Apply for a job (Candidates only)"""
    job = get_object_or_404(Job, pk=pk, is_active=True)

    if JobApplication.objects.filter(job=job, user=request.user).exists():
        messages.warning(request, 'You have already applied for this job.')
        return redirect('jobs:job_detail', pk=pk)

    if request.method == 'POST':
        cover_letter = request.POST.get('cover_letter')
        resume = request.FILES.get('resume')

        if cover_letter and resume:
            JobApplication.objects.create(
                job=job,
                user=request.user,
                cover_letter=cover_letter,
                resume=resume
            )
            messages.success(request, 'Your application has been submitted successfully!')
            return redirect('jobs:job_detail', pk=pk)
        else:
            messages.error(request, 'Please provide both cover letter and resume.')

    return render(request, 'jobs/apply_job.html', {'job': job})


# ---------------- Save Job ---------------- #
@login_required
def save_job(request, pk):
    """Save/unsave a job"""
    job = get_object_or_404(Job, pk=pk, is_active=True)

    if request.method == 'POST':
        saved_job, created = SavedJob.objects.get_or_create(user=request.user, job=job)
        if created:
            messages.success(request, 'Job saved successfully!')
        else:
            saved_job.delete()
            messages.info(request, 'Job removed from saved jobs.')

    return redirect('jobs:job_detail', pk=pk)


# ---------------- Company List & Detail ---------------- #
def company_list(request):
    if request.user.is_authenticated:
        try:
            user_type = request.user.profile.user_type
        except UserProfile.DoesNotExist:
            user_type = None
        if user_type == 'employer' and hasattr(request.user, 'company'):
            return redirect('jobs:company_detail', pk=request.user.company.pk)

    companies = Company.objects.all().order_by('name')
    search_query = request.GET.get('search')
    if search_query:
        companies = companies.filter(Q(name__icontains=search_query) | Q(industry__icontains=search_query))

    paginator = Paginator(companies, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {'page_obj': page_obj, 'search_query': search_query}
    return render(request, 'jobs/company_list.html', context)


def company_detail(request, pk):
    company = get_object_or_404(Company, pk=pk)
    if request.user.is_authenticated:
        try:
            user_type = request.user.profile.user_type
        except UserProfile.DoesNotExist:
            user_type = None
        if user_type == 'employer' and hasattr(request.user, 'company') and request.user.company != company:
            messages.warning(request, "Employers can only view their own company profile.")
            return redirect('jobs:company_detail', pk=request.user.company.pk)

    jobs = Job.objects.filter(company=company, is_active=True).order_by('-created_at')
    context = {'company': company, 'jobs': jobs}
    return render(request, 'jobs/company_detail.html', context)


# ---------------- User Applications ---------------- #
@login_required
def my_applications(request):
    applications = JobApplication.objects.filter(user=request.user).order_by('-applied_at')
    context = {'applications': applications}
    return render(request, 'jobs/my_applications.html', context)


@login_required
def saved_jobs(request):
    saved_jobs = SavedJob.objects.filter(user=request.user).order_by('-saved_at')
    context = {'saved_jobs': saved_jobs}
    return render(request, 'jobs/saved_jobs.html', context)


# ---------------- Post Job (Employer only) ---------------- #

@login_required
def post_job(request):
    """Post a new job (Employers only)"""
    
    if request.user.profile.user_type != 'employer':
        messages.error(request, "Only employers can post jobs.")
        return redirect('jobs:home')

    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        category_id = request.POST.get('category')
        location_id = request.POST.get('location')
        job_type_id = request.POST.get('job_type')
        salary_min = request.POST.get('salary_min')
        salary_max = request.POST.get('salary_max')

        if title and description:
            Job.objects.create(
                title=title,
                description=description,
                company=request.user.company,  
                category_id=category_id,
                location_id=location_id,
                job_type_id=job_type_id,
                salary_min=salary_min or 0,
                salary_max=salary_max or 0,
                is_active=True
            )
            messages.success(request, "Job posted successfully!")
            return redirect('jobs:job_list')
        else:
            messages.error(request, "Please fill all required fields.")

    context = {
        'categories': Category.objects.all(),
        'locations': Location.objects.all(),
        'job_types': JobType.objects.all(),
    }
    return render(request, 'jobs/post_job.html', context)
