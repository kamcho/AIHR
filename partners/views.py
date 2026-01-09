from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView, CreateView, UpdateView, DetailView, ListView
from django.urls import reverse_lazy
from django.contrib import messages
from django.db.models import Count, Q
from django.utils import timezone
from datetime import timedelta, datetime
from .models import Partner, Job, JobApplication, JobFormField, FormField, JobRequirement
from api.models import  ExtractedApplicationData

from .forms import JobInitializationForm, JobRequirementForm
from django.http import JsonResponse
from users.management.commands.create_google_form import create_google_form
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from django.core.management import call_command
from io import StringIO

@login_required
@require_POST
def sync_form_responses(request, job_id):
    job = get_object_or_404(Job, id=job_id, partner=request.user.company)
    
    if not job.google_form_id:
        messages.error(request, "This job has no associated Google Form")
        return redirect('job_details', pk=job_id)
    
    try:
        # Capture the output
        out = StringIO()
        # Call the management command
        call_command('fetch_form_responses', job_id=job_id, stdout=out)
        
        # Get the output and extract the count (it will be the last line)
        output_lines = out.getvalue().strip().split('\n')
        count = int(output_lines[-1])  # Get the last line which contains the count
        
        if count > 0:
            messages.success(request, f"Successfully synced {count} new responses!")
        else:
            messages.info(request, "No new responses to sync.")
            
    except Exception as e:
        messages.error(request, f"Error syncing responses: {str(e)}")
    
    return redirect('job_details', pk=job_id)

class PartnerDashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'partners/dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        partner = get_object_or_404(Partner, id=self.request.user.company.id)        
        # Get all jobs posted by the partner
        jobs = Job.objects.filter(partner=partner).order_by('-created_at')
        
        # Get job statistics
        total_jobs = jobs.count()
        active_jobs = jobs.filter(is_active=True).count()
        
        # Get application statistics
        total_applications = JobApplication.objects.filter(job__partner=partner).count()
        recent_applications = JobApplication.objects.filter(
            job__partner=partner,
            created_at__gte=timezone.now() - timedelta(days=30)
        ).count()
        
        # Get applications by status
        applications_by_status = JobApplication.objects.filter(
            job__partner=partner
        ).values('status').annotate(count=Count('id'))
        
        # Get recent applications
        recent_applications_list = JobApplication.objects.filter(
            job__partner=partner
        ).order_by('-created_at')[:5]
        
        # Get jobs with application counts
        jobs_with_applications = []
        for job in jobs:
            application_count = JobApplication.objects.filter(job=job).count()
            jobs_with_applications.append({
                'job': job,
                'application_count': application_count
            })
        
        context.update({
            'partner': partner,
            'total_jobs': total_jobs,
            'active_jobs': active_jobs,
            'total_applications': total_applications,
            'recent_applications': recent_applications,
            'applications_by_status': applications_by_status,
            'recent_applications_list': recent_applications_list,
            'jobs_with_applications': jobs_with_applications,
        })
        return context

class JobDetailView(LoginRequiredMixin, DetailView):
    model = Job
    template_name = 'partners/job_details.html'
    context_object_name = 'job'

    def get_queryset(self):
        return Job.objects.filter(partner=self.request.user.company)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        job = self.get_object()
        
        # Get form fields count
        form_fields_count = job.form_fields.count()
        context['has_form_fields'] = form_fields_count > 0
        
        # Get applications with their status counts
        applications = job.applications.all()
        
        # Get applications by status for the chart
        applications_by_status = applications.values('status').annotate(
            count=Count('id')
        ).order_by('status')
        
        # Format the status data for the template
        formatted_status_data = []
        for status in applications_by_status:
            formatted_status_data.append({
                'status_code': status['status'],
                'status_display': dict(JobApplication.STATUS_CHOICES)[status['status']],
                'count': status['count']
            })
        
        # Add any missing statuses with 0 count
        existing_statuses = {s['status'] for s in applications_by_status}
        for status_code, status_display in JobApplication.STATUS_CHOICES:
            if status_code not in existing_statuses:
                formatted_status_data.append({
                    'status_code': status_code,
                    'status_display': status_display,
                    'count': 0
                })
        
        # Get search query if any
        search_query = self.request.GET.get('search', '')
        if search_query:
            applications = applications.filter(id_number__icontains=search_query)
        
        context.update({
            'applications': applications.order_by('-created_at'),
            'applications_by_status': formatted_status_data,
            'total_applications': applications.count(),
            'current_filters': {
                'search': search_query
            }
        })
        
        return context

class InitializeJob(LoginRequiredMixin, CreateView):
    model = Job
    form_class = JobInitializationForm
    template_name = 'partners/initialize_job.html'

    def form_valid(self, form):
        job = form.save(commit=False)
        job.partner = self.request.user.company
        job.save()
        messages.success(self.request, 'Job created successfully! Now add custom application fields.')
        return redirect('create_job', pk=job.pk)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = self.get_form()
        return context

class CreateJobView(LoginRequiredMixin, TemplateView):
    template_name = 'partners/create_job.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        job_id = self.kwargs.get('pk')
        job = get_object_or_404(Job, pk=job_id, partner=self.request.user.company)
        context['job'] = job
        context['field_types'] = JobFormField.FIELD_TYPES
        context['existing_fields'] = job.form_fields.all().order_by('order')
        return context

    def post(self, request, *args, **kwargs):
        job_id = self.kwargs.get('pk')
        job = get_object_or_404(Job, pk=job_id, partner=self.request.user.company)
        
        fields_data_json = request.POST.get('fields_data')
        if not fields_data_json:
            messages.error(request, 'No form fields data received')
            return redirect('create_job', pk=job.pk)

        try:
            import json
            fields_data = json.loads(fields_data_json)
            
            # Check if there's more than one ID number field
            id_number_fields = [field for field in fields_data if field.get('is_id_number', False)]
            if len(id_number_fields) > 1:
                messages.error(request, 'Only one field can be marked as ID Number Field')
                return redirect('create_job', pk=job.pk)
            
            # Clear existing form fields for this job before adding new ones
            job.form_fields.all().delete()
            
            # Create new form fields
            for index, field_data in enumerate(fields_data):
                try:
                    # Convert options to JSON if present
                    options = None
                    if field_data.get('options'):
                        options = json.dumps(field_data['options'])
                    
                    JobFormField.objects.create(
                        job=job,
                        name=field_data['name'],
                        label=field_data['label'],
                        field_type=field_data['type'],
                        help_text=field_data.get('help_text', ''),
                        required=field_data.get('required', True),
                        order=index,
                        options=options,
                        is_id_number=field_data.get('is_id_number', False)
                    )
                except Exception as e:
                    messages.error(request, f'Error creating field {field_data.get("label")}: {str(e)}')
                    return redirect('create_job', pk=job.pk)
            
            messages.success(request, 'Application fields updated successfully!')
            return redirect('job_details', pk=job.pk)
            
        except json.JSONDecodeError:
            messages.error(request, 'Invalid form fields data')
            return redirect('create_job', pk=job.pk)
        except Exception as e:
            messages.error(request, f'Error processing form fields: {str(e)}')
            return redirect('create_job', pk=job.pk)

class EditJobView(LoginRequiredMixin, UpdateView):
    model = Job
    template_name = 'partners/job_form.html'
    fields = ['title', 'job_type', 'location', 'description', 'is_active']
    success_url = reverse_lazy('dashboard')

    def get_queryset(self):
        return Job.objects.filter(partner=self.request.user.company)

    def get_success_url(self):
        return reverse_lazy('job_details', kwargs={'pk': self.object.pk})

    def form_valid(self, form):
        messages.success(self.request, 'Job updated successfully!')
        return super().form_valid(form)

class ActivateJobView(LoginRequiredMixin, UpdateView):
    model = Job
    fields = ['is_active']
    template_name = 'partners/activate_job.html'
    success_url = reverse_lazy('dashboard')

    def get_queryset(self):
        return Job.objects.filter(partner=self.request.user.company)

    def get_success_url(self):
        return reverse_lazy('job_details', kwargs={'pk': self.object.pk})

    def form_valid(self, form):
        form.instance.is_active = True
        messages.success(self.request, 'Job activated successfully!')
        return super().form_valid(form)

class DeactivateJobView(LoginRequiredMixin, UpdateView):
    model = Job
    fields = ['is_active']
    template_name = 'partners/deactivate_job.html'
    success_url = reverse_lazy('dashboard')

    def get_queryset(self):
        return Job.objects.filter(partner=self.request.user.company)

    def get_success_url(self):
        return reverse_lazy('job_details', kwargs={'pk': self.object.pk})

    def form_valid(self, form):
        form.instance.is_active = False
        messages.success(self.request, 'Job deactivated successfully!')
        return super().form_valid(form)

class ApplicationDetailView(LoginRequiredMixin, DetailView):
    model = JobApplication
    template_name = 'partners/application_details.html'
    context_object_name = 'application'

    def get_queryset(self):
        return JobApplication.objects.filter(job__partner=self.request.user.company)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        application = self.get_object()
        
        # Get all form fields ordered by their order field
        form_fields = application.job.form_fields.all().order_by('order')
        
        # Create a mapping of field IDs to their order
        field_order_map = {field.id: field.order for field in form_fields}
        if application.submitted_by == 'SYSTEM':
            field_order_map.update({field.google_question_id: field.order for field in form_fields})
        
        # Process application data to include field information
        processed_data = []
        for key, value in application.data.items():
            try:
                if application.submitted_by == 'SYSTEM':
                    field = application.job.form_fields.get(id=key)
                else:
                    field = application.job.form_fields.get(google_question_id=key)
                
                processed_data.append({
                'label': field.label,
                'value': value,
                    'field_type': field.field_type,
                    'order': field.order
                })
            except JobFormField.DoesNotExist as e:
                # If field not found, still show the data
                messages.error(self.request, str(e))
                processed_data.append({
                    'label': key,
                    'value': value,
                    'field_type': 'text',
                    'order': 999  # Put unknown fields at the end
                })
        
        # Sort the processed data by order
        processed_data.sort(key=lambda x: x['order'])
        
        context['processed_data'] = processed_data
        return context

    def post(self, request, *args, **kwargs):
        application = self.get_object()
        action = request.POST.get('action')

        if action == 'reject':
            reject_reason = request.POST.get('reject_reason', '')
            application.status = 'REJECTED'
            application.notes = f"Rejected: {reject_reason}" if reject_reason else "Application rejected"
            application.save()
        elif action == 'update_status':
            new_status = request.POST.get('status')
            if new_status in dict(JobApplication.STATUS_CHOICES):
                application.status = new_status
                application.save()

        return redirect('application_details', pk=application.pk)

class UpdateApplicationStatusView(LoginRequiredMixin, UpdateView):
    model = JobApplication
    template_name = 'partners/application_status_form.html'
    fields = ['status']
    
    def get_queryset(self):
        return JobApplication.objects.filter(job__partner__user=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['status_choices'] = JobApplication.STATUS_CHOICES
        return context

    def form_valid(self, form):
        old_status = self.object.status
        response = super().form_valid(form)
        new_status = form.instance.status
        
        # Add success message
        messages.success(
            self.request,
            f'Application status updated from {self.object.get_status_display(old_status)} to {self.object.get_status_display(new_status)}'
        )
        return response

    def get_success_url(self):
        return reverse_lazy('job_details', kwargs={'pk': self.object.job.id})

class CreateGoogleFormView(LoginRequiredMixin, TemplateView):
    template_name = 'partners/create_google_form.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        job = get_object_or_404(Job, id=self.kwargs['job_id'], partner=self.request.user.company)
        context['job'] = job
        context['has_form_fields'] = job.form_fields.exists()
        return context

    def post(self, request, *args, **kwargs):
        job = get_object_or_404(Job, id=self.kwargs['job_id'], partner=self.request.user.company)
        admin_email = request.POST.get('admin_email')
        
        if not admin_email:
            messages.error(request, 'Please provide an admin email address.')
            return self.render_to_response(self.get_context_data())
        
        try:
            form_url = create_google_form(job.id, admin_email)
            if form_url:
                messages.success(request, f'Google Form created successfully! You can access it at: {form_url}')
                return redirect('job_details', pk=job.id)
            else:
                messages.error(request, 'Failed to create Google Form')
        except Exception as e:
            messages.error(request, f'Error creating Google Form: {str(e)}')
        
        return self.render_to_response(self.get_context_data())

class RecruitingDash(LoginRequiredMixin, TemplateView):
    template_name = 'partners/recruiting_dash.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get all jobs for the partner
        jobs = Job.objects.filter(partner=self.request.user.company).order_by('-created_at')
        
        # Get the selected job or default to the first one
        selected_job_id = self.request.GET.get('job')
        if selected_job_id:
            selected_job = get_object_or_404(Job, id=selected_job_id, partner=self.request.user.company)
        else:
            selected_job = jobs.first()
            if not selected_job:
                return context
        
        # Get form fields for the selected job
        form_fields = selected_job.form_fields.all().order_by('order')
        
        # Get applications
        applications = JobApplication.objects.filter(job=selected_job)
        
        # Get all ExtractedApplicationData IDs for this job's applications
        extracted_data_ids = ExtractedApplicationData.objects.filter(
            application__in=applications
        ).values_list('application_id', flat=True)
        
        # Apply filters
        search_query = self.request.GET.get('search', '')
        status_filter = self.request.GET.get('status', '')
        date_from = self.request.GET.get('date_from', '')
        date_to = self.request.GET.get('date_to', '')
        
        if search_query:
            applications = applications.filter(id_number__icontains=search_query)
        
        if status_filter:
            applications = applications.filter(status=status_filter)
        
        if date_from:
            applications = applications.filter(created_at__gte=date_from)
        
        if date_to:
            applications = applications.filter(created_at__lte=date_to)
        
        # Apply form field filters
        for field in form_fields:
            field_value = self.request.GET.get(f'field_{field.id}', '')
            if field_value:
                if field.field_type == 'TEXT':
                    applications = applications.filter(data__icontains=field_value)
                else:
                    applications = applications.filter(data__exact=field_value)
        
        # Order applications
        applications = applications.order_by('-created_at')
        
        context.update({
            'jobs': jobs,
            'selected_job': selected_job,
            'form_fields': form_fields,
            'applications': applications,
            'extracted_data_ids': set(extracted_data_ids),  # Convert to set for O(1) lookup
            'status_choices': JobApplication.STATUS_CHOICES,
            'current_filters': {
                'search': search_query,
                'status': status_filter,
                'date_from': date_from,
                'date_to': date_to,
                **{f'field_{field.id}': self.request.GET.get(f'field_{field.id}', '') for field in form_fields}
            }
        })
        return context

class JobRequirementsView(LoginRequiredMixin, TemplateView):
    template_name = 'partners/job_requirements.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        job_id = self.kwargs.get('job_id')
        job = get_object_or_404(Job, id=job_id, partner=self.request.user.company)
        
        # Get existing requirements
        requirements = job.requirements.all().order_by('order', 'priority', 'created_at')
        
        # Create a form for new requirement
        form = JobRequirementForm()
        
        context.update({
            'job': job,
            'requirements': requirements,
            'form': form,
            'requirement_types': JobRequirement.REQUIREMENT_TYPE_CHOICES,
            'priority_choices': JobRequirement.PRIORITY_CHOICES,
        })
        return context

    def post(self, request, *args, **kwargs):
        job_id = self.kwargs.get('job_id')
        job = get_object_or_404(Job, id=job_id, partner=self.request.user.company)
        
        form = JobRequirementForm(request.POST)
        if form.is_valid():
            requirement = form.save(commit=False)
            requirement.job = job
            requirement.save()
            messages.success(request, 'Requirement added successfully!')
            return redirect('job_requirements', job_id=job.id)
        else:
            messages.error(request, 'Please correct the errors below.')
            return self.render_to_response(self.get_context_data(form=form))

@login_required
@require_POST
def delete_requirement(request, job_id, requirement_id):
    job = get_object_or_404(Job, id=job_id, partner=request.user.company)
    requirement = get_object_or_404(JobRequirement, id=requirement_id, job=job)
    requirement.delete()
    messages.success(request, 'Requirement deleted successfully!')
    return redirect('job_requirements', job_id=job.id)

@login_required
@require_POST
def update_requirement(request, job_id, requirement_id):
    job = get_object_or_404(Job, id=job_id, partner=request.user.company)
    requirement = get_object_or_404(JobRequirement, id=requirement_id, job=job)
    
    form = JobRequirementForm(request.POST, instance=requirement)
    if form.is_valid():
        form.save()
        messages.success(request, 'Requirement updated successfully!')
        return redirect('job_requirements', job_id=job.id)
    else:
        messages.error(request, 'Please correct the errors below.')
        return redirect('job_requirements', job_id=job.id)

@login_required
def ai_processing(request):
    # Get the selected job or default to the first one
    jobs = Job.objects.filter(partner=request.user.company)
    selected_job_id = request.GET.get('job')
    if selected_job_id:
        selected_job = get_object_or_404(Job, id=selected_job_id, partner=request.user.company)
    else:
        selected_job = jobs.first()
        if not selected_job:
            return redirect('dashboard')

    # Get applications that haven't been processed yet
    applications = JobApplication.objects.filter(
        job=selected_job,
        ai_processed=False
    ).order_by('-created_at')

    if request.method == 'POST':
        application_ids = request.POST.getlist('application_ids')
        if application_ids:
            # Process the selected applications
            for application_id in application_ids:
                application = get_object_or_404(JobApplication, id=application_id, job=selected_job)
                
                # Extract data from the application
                extracted_data = {}
                
                # Extract basic information
                extracted_data['id_number'] = application.id_number
                extracted_data['status'] = application.status
                extracted_data['created_at'] = application.created_at.isoformat()
                
                # Extract form data
                if application.data:
                    extracted_data['form_data'] = application.data
                
                # Extract resume data if available
                if application.resume:
                    extracted_data['resume_url'] = application.resume.url
                    extracted_data['resume_filename'] = application.resume.name
                
                # Extract cover letter data if available
                if application.cover_letter:
                    extracted_data['cover_letter_url'] = application.cover_letter.url
                    extracted_data['cover_letter_filename'] = application.cover_letter.name
                
                # Create ExtractedApplicationData
                ExtractedApplicationData.objects.create(
                    application=application,
                    extracted_data=extracted_data
                )
                
                # Mark application as processed
                application.ai_processed = True
                application.save()

            messages.success(request, f'Successfully processed {len(application_ids)} applications.')
            return redirect('recruiting_dash')

    context = {
        'jobs': jobs,
        'selected_job': selected_job,
        'applications': applications,
    }
    return render(request, 'partners/ai_processing.html', context)
