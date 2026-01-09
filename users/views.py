from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import TemplateView, CreateView, UpdateView, ListView, DetailView
from django.contrib.auth import authenticate, login, logout
from django.urls import reverse_lazy
from .models import MyUser, PersonalProfile, UploadedPicture, PublicParticipationTopic, FormSubmission
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.contrib import messages
import random
import string
from datetime import datetime, timedelta
import json
from django import forms
from django.utils import timezone
from django.db import models
from django.core.paginator import Paginator
from django.views import View
import os
from django.core.files.base import File
from django.conf import settings

# Create your views here.

class UserRegistrationForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput())
    confirm_password = forms.CharField(widget=forms.PasswordInput())
    email = forms.EmailField(required=True)
    phone = forms.CharField(required=True)

    class Meta:
        model = MyUser
        fields = ['id_number', 'first_name', 'last_name', 'email', 'phone', 'password']

    def clean_confirm_password(self):
        password = self.cleaned_data.get('password')
        confirm_password = self.cleaned_data.get('confirm_password')
        if password and confirm_password and password != confirm_password:
            raise forms.ValidationError("Passwords don't match")
        return confirm_password

    def clean_id_number(self):
        id_number = self.cleaned_data.get('id_number')
        if MyUser.objects.filter(id_number=id_number).exists():
            raise forms.ValidationError("This ID number is already registered")
        return id_number

class UserRegistrationView(CreateView):
    model = MyUser
    form_class = UserRegistrationForm
    template_name = 'users/register.html'
    success_url = reverse_lazy('login')

    def form_valid(self, form):
        try:
            # Create the user first
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.save()  # Save the user first

            # Create the profile with the saved user
            PersonalProfile.objects.create(
                user=user,
                first_name=form.cleaned_data['first_name'],
                last_name=form.cleaned_data['last_name'],
                email=form.cleaned_data['email'],
                phone=form.cleaned_data['phone'],
                gender='O',  # Default gender
                location='',  # Default location
            )

            messages.success(self.request, 'Registration successful! Please login.')
            return super().form_valid(form)
        except Exception as e:
            # If anything fails, delete the user if it was created
            if 'user' in locals():
                user.delete()
            messages.error(self.request, f'Registration failed: {str(e)}')
            return self.form_invalid(form)

    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('topics')
        return super().get(request, *args, **kwargs)

class LandingPageView(TemplateView):
    template_name = 'users/landing.html'

def mask_email(email):
    if not email or '@' not in email:
        return email
    name, domain = email.split('@')
    # Mask 70% of characters before @
    mask_length = int(len(name) * 0.7)
    masked = '*' * mask_length + name[mask_length:]
    return masked + '@' + domain

def mask_phone(phone):
    if not phone or len(phone) < 4:
        return phone
    # Remove any non-digit characters
    digits = ''.join(filter(str.isdigit, phone))
    if len(digits) < 4:
        return phone
    # Show only last 3 digits
    masked = '*' * (len(digits)-3) + digits[-3:]
    return masked

class UserLoginView(TemplateView):
    template_name = 'users/login.html'

    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('dashboard')
        return super().get(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        id_number = request.POST.get('id_number')
        password = request.POST.get('password')

        if not id_number or not password:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'error': 'Please enter both ID number and password.'
                })
            return render(request, self.template_name, {
                'error_message': 'Please enter both ID number and password.'
            })

        user = authenticate(request, username=id_number, password=password)
        
        if user is not None:
            try:
                profile = user.profile
                # Store user info in session instead of logging in
                request.session['pending_user_id'] = user.id
                request.session['pending_user_email'] = profile.email
                request.session['pending_user_phone'] = profile.phone
                
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': True,
                        'email': profile.email,
                        'phone': profile.phone
                    })
                return render(request, self.template_name, {
                    'email': profile.email,
                    'phone': profile.phone
                })
            except Exception as e:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'error': str(e)
                    })
                return render(request, self.template_name, {
                    'error_message':str(e)
                })
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'error': 'Invalid ID number or password.'
                })
            return render(request, self.template_name, {
                'error_message': 'Invalid ID number or password.'
            })

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        show_delivery_method_modal = self.request.session.pop('show_delivery_method_modal', False)
        show_otp_modal = self.request.session.pop('show_otp_modal', False)
        email = self.request.session.pop('email', '')
        phone = self.request.session.pop('phone', '')
        context['show_delivery_method_modal'] = show_delivery_method_modal
        context['show_otp_modal'] = show_otp_modal
        context['email'] = email
        context['phone'] = phone
        return context

class UserLogoutView(TemplateView):
    template_name = 'users/landing.html'
    next_page = reverse_lazy('landing')

    def get(self, request, *args, **kwargs):
        logout(request)
        return redirect(self.next_page)

def generate_otp():
    """Generate a 6-digit OTP"""
    return ''.join(random.choices(string.digits, k=6))

def send_otp(request):
    """Handle OTP delivery method selection and sending"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            delivery_method = data.get('delivery_method')
            
            if not delivery_method or delivery_method not in ['email', 'phone']:
                return JsonResponse({
                    'success': False,
                    'error': 'Invalid delivery method'
                })
            
            # Get pending user info from session
            user_id = request.session.get('pending_user_id')
            if not user_id:
                return JsonResponse({
                    'success': False,
                    'error': 'Session expired. Please login again.'
                })
            
            try:
                user = MyUser.objects.get(id=user_id)
                profile = user.profile
            except (MyUser.DoesNotExist, PersonalProfile.DoesNotExist):
                return JsonResponse({
                    'success': False,
                    'error': 'User profile not found'
                })
            
            # Generate OTP
            otp = generate_otp()
            
            # Store OTP in session with expiration
            request.session['otp'] = {
                'code': otp,
                'expires_at': (datetime.now() + timedelta(minutes=2)).isoformat(),
                'delivery_method': delivery_method
            }
            
            # TODO: Implement actual OTP sending via email/SMS
            # For development, print the OTP to console
            print(f"OTP for {user.id_number}: {otp}")
            
            # Set session variable to show OTP input modal
            request.session['show_otp_modal'] = True
            
            return JsonResponse({
                'success': True,
                'message': f'OTP sent to your {delivery_method}',
                'show_otp_modal': True
            })
            
        except json.JSONDecodeError:
            return JsonResponse({
                'success': False,
                'error': 'Invalid request data'
            })
        except Exception as e:
            print(f"Error sending OTP: {str(e)}")  # For debugging
            return JsonResponse({
                'success': False,
                'error': 'An error occurred while sending OTP'
            })
    
    return JsonResponse({
        'success': False,
        'error': 'Invalid request method'
    })

def verify_otp(request):
    """Verify the OTP entered by the user"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            entered_otp = data.get('otp')
            
            # Get stored OTP from session
            stored_otp_data = request.session.get('otp')
            
            if not stored_otp_data:
                return JsonResponse({
                    'success': False,
                    'error': 'No OTP found. Please request a new one.'
                })
            
            # Check if OTP has expired
            expires_at = datetime.fromisoformat(stored_otp_data['expires_at'])
            if datetime.now() > expires_at:
                return JsonResponse({
                    'success': False,
                    'error': 'OTP has expired. Please request a new one.'
                })
            
            # Verify OTP
            if entered_otp == stored_otp_data['code']:
                # Get pending user from session
                user_id = request.session.get('pending_user_id')
                if not user_id:
                    return JsonResponse({
                        'success': False,
                        'error': 'Session expired. Please login again.'
                    })
                
                # Get user and log them in
                try:
                    user = MyUser.objects.get(id=user_id)
                    login(request, user)
                    
                    # Clear session data
                    del request.session['otp']
                    del request.session['pending_user_id']
                    del request.session['pending_user_email']
                    del request.session['pending_user_phone']
                    
                    # Return success response with redirect URL
                    response = JsonResponse({
                        'success': True,
                        'message': 'OTP verified successfully',
                        'redirect_url': '/site/topics/'  # Updated URL
                    })
                    print("Sending response:", response.content)  # Debug log
                    return response
                except MyUser.DoesNotExist:
                    return JsonResponse({
                        'success': False,
                        'error': 'User not found. Please login again.'
                    })
            else:
                return JsonResponse({
                    'success': False,
                    'error': 'Invalid OTP'
                })
                
        except Exception as e:
            print(f"Error verifying OTP: {str(e)}")  # For debugging
            return JsonResponse({
                'success': False,
                'error': 'An error occurred while verifying OTP'
            })
    
    return JsonResponse({
        'success': False,
        'error': 'Invalid request method'
    })

class UserProfileForm(forms.ModelForm):
    class Meta:
        model = PersonalProfile
        fields = ['email', 'address', 'city', 'state', 'zip_code', 'date_of_birth']
        widgets = {
            'address': forms.Textarea(attrs={'rows': 3}),
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),
        }

class UserProfileView(LoginRequiredMixin, TemplateView):
    template_name = 'users/profile.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        try:
            context['profile'] = self.request.user.profile
        except PersonalProfile.DoesNotExist:
            context['profile'] = None
        return context

class UserProfileEditView(LoginRequiredMixin, UpdateView):
    model = PersonalProfile
    form_class = UserProfileForm
    template_name = 'users/profile_edit.html'
    success_url = reverse_lazy('profile')

    def get_object(self, queryset=None):
        try:
            return self.request.user.profile
        except PersonalProfile.DoesNotExist:
            return PersonalProfile.objects.create(user=self.request.user)

    def form_valid(self, form):
        messages.success(self.request, 'Profile updated successfully.')
        return super().form_valid(form)

class UserSettingsForm(forms.ModelForm):
    current_password = forms.CharField(widget=forms.PasswordInput(), required=False)
    new_password = forms.CharField(widget=forms.PasswordInput(), required=False)
    confirm_password = forms.CharField(widget=forms.PasswordInput(), required=False)

    class Meta:
        model = MyUser
        fields = ['first_name', 'last_name']

    def clean(self):
        cleaned_data = super().clean()
        current_password = cleaned_data.get('current_password')
        new_password = cleaned_data.get('new_password')
        confirm_password = cleaned_data.get('confirm_password')

        if any([current_password, new_password, confirm_password]):
            if not all([current_password, new_password, confirm_password]):
                raise forms.ValidationError("All password fields are required when changing password.")
            
            if not self.instance.check_password(current_password):
                raise forms.ValidationError("Current password is incorrect.")
            
            if new_password != confirm_password:
                raise forms.ValidationError("New passwords don't match.")
            
            if len(new_password) < 8:
                raise forms.ValidationError("New password must be at least 8 characters long.")

        return cleaned_data

class UserSettingsView(LoginRequiredMixin, UpdateView):
    model = MyUser
    form_class = UserSettingsForm
    template_name = 'users/settings.html'
    success_url = reverse_lazy('settings')

    def get_object(self, queryset=None):
        return self.request.user

    def form_valid(self, form):
        if form.cleaned_data.get('new_password'):
            self.object.set_password(form.cleaned_data['new_password'])
        return super().form_valid(form)

class PictureUploadView(PermissionRequiredMixin, CreateView):
    model = UploadedPicture
    template_name = 'users/picture_upload.html'
    fields = ['image', 'description']
    permission_required = 'users.can_capture_pictures'
    success_url = reverse_lazy('picture_list')

    def form_valid(self, form):
        form.instance.uploaded_by = self.request.user
        if not form.instance.image:
            # Set default image if none provided
            default_image_path = os.path.join(settings.MEDIA_ROOT, 'uploads', 'pictures', 'ugly.PNG')
            if os.path.exists(default_image_path):
                with open(default_image_path, 'rb') as f:
                    form.instance.image.save('ugly.PNG', File(f), save=False)
        return super().form_valid(form)

class PictureListView(PermissionRequiredMixin, ListView):
    model = UploadedPicture
    template_name = 'users/picture_list.html'
    permission_required = 'users.can_capture_pictures'
    context_object_name = 'pictures'

    def get_queryset(self):
        return UploadedPicture.objects.filter(uploaded_by=self.request.user).order_by('-uploaded_at')

class PictureVerifyView(PermissionRequiredMixin, UpdateView):
    model = UploadedPicture
    template_name = 'users/picture_verify.html'
    fields = ['is_verified']
    permission_required = 'users.can_verify_pictures'
    success_url = reverse_lazy('picture_list')

    def form_valid(self, form):
        form.instance.verified_by = self.request.user
        form.instance.verified_at = timezone.now()
        return super().form_valid(form)

class PublicParticipationTopicsView(ListView):
    model = PublicParticipationTopic
    template_name = 'users/topics.html'
    context_object_name = 'topics'
    paginate_by = 10

    def get_queryset(self):
        now = timezone.now()
        return PublicParticipationTopic.objects.filter(
            status='published'
        ).order_by(
            # First show active topics (between start and end date)
            models.Case(
                models.When(
                    start_date__lte=now,
                    end_date__gte=now,
                    then=0
                ),
                default=1
            ),
            # Then order by end date (closest to ending first)
            'end_date'
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['active_topics'] = self.get_queryset().filter(
            start_date__lte=timezone.now(),
            end_date__gte=timezone.now()
        )
        context['upcoming_topics'] = self.get_queryset().filter(
            start_date__gt=timezone.now()
        )
        context['closed_topics'] = self.get_queryset().filter(
            end_date__lt=timezone.now()
        )
        return context

class PublicParticipationTopicDetailView(DetailView):
    model = PublicParticipationTopic
    template_name = 'users/topic_detail.html'
    context_object_name = 'topic'
    slug_url_kwarg = 'slug'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        topic = self.get_object()
        
        # Update view count only if user hasn't viewed this topic before
        if self.request.user.is_authenticated:
            # Check if this is the first time this user is viewing the topic
            if not topic.submissions.filter(submitted_by=self.request.user).exists():
                # Check if user has viewed this topic before
                if not hasattr(self.request.session, 'viewed_topics'):
                    self.request.session['viewed_topics'] = []
                
                if topic.id not in self.request.session['viewed_topics']:
                    topic.total_views += 1
                    topic.save(update_fields=['total_views'])
                    self.request.session['viewed_topics'].append(topic.id)
                    self.request.session.modified = True
        
        # Calculate actual submission count
        total_submissions = topic.submissions.count()
        if total_submissions != topic.total_submissions:
            topic.total_submissions = total_submissions
            topic.save(update_fields=['total_submissions'])
        
        context['is_active'] = topic.is_active()
        context['remaining_days'] = topic.get_remaining_days()
        context['participation_rate'] = topic.get_participation_rate()
        
        # Check if user has submitted a response
        if self.request.user.is_authenticated:
            context['has_submitted'] = FormSubmission.objects.filter(
                topic=topic,
                submitted_by=self.request.user
            ).exists()
        
        # Get analytics data
        submissions = topic.submissions.select_related('submitted_by__profile')
        
        # Gender distribution
        gender_data = {}
        for submission in submissions:
            if hasattr(submission.submitted_by, 'profile'):
                gender = submission.submitted_by.profile.gender
                gender_data[gender] = gender_data.get(gender, 0) + 1
        context['gender_analytics'] = gender_data
        
        # Location distribution
        location_data = {}
        for submission in submissions:
            if hasattr(submission.submitted_by, 'profile'):
                location = submission.submitted_by.profile.location
                if location:
                    location_data[location] = location_data.get(location, 0) + 1
        context['location_analytics'] = location_data
        
        # Age distribution
        age_data = {
            '18-24': 0,
            '25-34': 0,
            '35-44': 0,
            '45-54': 0,
            '55+': 0
        }
        for submission in submissions:
            if submission.submitted_by:
                try:
                    age = submission.submitted_by.profile.get_age()
                    if age:
                        if age < 25:
                            age_data['18-24'] += 1
                        elif age < 35:
                            age_data['25-34'] += 1
                        elif age < 45:
                            age_data['35-44'] += 1
                        elif age < 55:
                            age_data['45-54'] += 1
                        else:
                            age_data['55+'] += 1
                except PersonalProfile.DoesNotExist:
                    continue
        context['age_analytics'] = age_data
        
        # Submission status distribution
        status_data = {}
        for submission in submissions:
            status = submission.status
            status_data[status] = status_data.get(status, 0) + 1
        context['status_analytics'] = status_data
        
        # Daily submission trend (for JavaScript)
        daily_submissions = {}
        for submission in submissions:
            date = submission.created_at.date().isoformat()  # Convert date to string
            daily_submissions[date] = daily_submissions.get(date, 0) + 1
        context['daily_submissions'] = json.dumps(daily_submissions)
        
        # Add JSON versions for JavaScript
        context['gender_analytics_json'] = json.dumps(gender_data)
        context['age_analytics_json'] = json.dumps(age_data)
        context['location_analytics_json'] = json.dumps(location_data)
        context['status_analytics_json'] = json.dumps(status_data)

        # Google Form submission analytics
        google_form_submissions = submissions.filter(submitted_by_type='GoogleForms')
        context['google_form_submissions_count'] = google_form_submissions.count()
        
        # Google Form submission trend
        google_form_daily_submissions = {}
        for submission in google_form_submissions:
            date = submission.created_at.date().isoformat()
            google_form_daily_submissions[date] = google_form_daily_submissions.get(date, 0) + 1
        context['google_form_daily_submissions'] = json.dumps(google_form_daily_submissions)
        
        # Google Form submission status distribution
        google_form_status_data = {}
        for submission in google_form_submissions:
            status = submission.status
            google_form_status_data[status] = google_form_status_data.get(status, 0) + 1
        context['google_form_status_analytics'] = google_form_status_data
        context['google_form_status_analytics_json'] = json.dumps(google_form_status_data)
        
        return context


# Replace the old dashboard function with the new class-based view

class ManageFlaggedFilesView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = UploadedPicture
    template_name = 'users/manage_flagged_files.html'
    context_object_name = 'page_obj'
    permission_required = 'users.can_verify_pictures'
    paginate_by = 12

    def get_queryset(self):
        queryset = UploadedPicture.objects.filter(
            status='flagged',
            uploaded_by=self.request.user
        ).select_related('topic')

        # Get topic_id from URL
        topic_id = self.kwargs.get('topic_id')
        if topic_id:
            queryset = queryset.filter(topic_id=topic_id)

        return queryset.order_by('-uploaded_at')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        topic_id = self.kwargs.get('topic_id')
        if topic_id:
            topic = get_object_or_404(
                PublicParticipationTopic,
                id=topic_id,
                allowed_list=self.request.user
            )
            context['current_topic'] = topic
            # Get active form fields for the topic
            context['topic_form_fields'] = topic.form_fields.filter(is_active=True).select_related('field')
        return context

# Replace the old function-based view with the new class-based view
manage_flagged_files = ManageFlaggedFilesView.as_view()

@login_required
def reject_upload(request, image_id):
    if request.method == 'POST':
        image = get_object_or_404(UploadedPicture, id=image_id, uploaded_by=request.user)
        
        # Get and validate ID number
        id_number = request.POST.get('id_number')
        if not id_number:
            return JsonResponse({
                'status': 'error',
                'message': 'ID number is required'
            })
        
        try:
            submitted_by_user = MyUser.objects.get(id_number=id_number)
        except MyUser.DoesNotExist:
            return JsonResponse({
                'status': 'error',
                'message': 'Invalid ID number'
            })
        
        # Update image status to rejected
        image.status = 'rejected'
        image.status_boolean = False
        image.active = False
        image.review_notes = request.POST.get('explanation', '')
        image.verified_by = request.user
        image.verified_at = timezone.now()
        image.save()
        
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'error'}, status=400)

@login_required
def update_image_explanation(request, image_id):
    if request.method == 'POST':
        image = get_object_or_404(UploadedPicture, id=image_id, uploaded_by=request.user)
        
        # Get and validate ID number
        id_number = request.POST.get('id_number')
        if not id_number:
            return JsonResponse({
                'status': 'error',
                'message': 'ID number is required'
            })
        
        try:
            submitted_by_user = MyUser.objects.get(id_number=id_number)
        except MyUser.DoesNotExist:
            return JsonResponse({
                'status': 'error',
                'message': 'Invalid ID number'
            })
        
        # Get form data
        form_data = {}
        if image.topic:
            topic_fields = image.topic.form_fields.filter(is_active=True).select_related('field')
            
            for topic_field in topic_fields:
                field_name = topic_field.field.name
                value = request.POST.get(field_name)
                
                # Validate the field
                is_valid, error = topic_field.validate_submission(value)
                if not is_valid:
                    return JsonResponse({
                        'status': 'error',
                        'message': f"Error in {topic_field.field.label}: {error}"
                    })
                
                form_data[field_name] = value
        
        # Create form submission
        if image.topic:
            FormSubmission.objects.create(
                topic=image.topic,
                submitted_by=submitted_by_user,  # Use the user found by ID number
                submitted_by_type='User',  # Set submission source to User
                data=form_data,
                status='approved',
                reviewed_by=request.user,  # Current logged-in user is the reviewer
                reviewed_at=timezone.now()
            )
        
        # Update image with all required fields
        image.review_notes = request.POST.get('explanation', '')
        image.is_verified = True
        image.verified_by = request.user
        image.verified_at = timezone.now()
        image.status = 'approved'
        image.status_boolean = True
        image.active = True
        image.save()
        
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'error'}, status=400)

class SubmitTopicViewView(LoginRequiredMixin, View):
    template_name = 'users/submit_topic_view.html'

    def get(self, request, topic_id):
        topic = get_object_or_404(PublicParticipationTopic, id=topic_id)
        if not topic.is_active():
            messages.error(request, 'This topic is no longer active.')
            return redirect('topics')
        
        context = {
            'topic': topic,
            'form_fields': topic.form_fields.filter(is_active=True).select_related('field')
        }
        return render(request, self.template_name, context)

    def post(self, request, topic_id):
        topic = get_object_or_404(PublicParticipationTopic, id=topic_id)
        if not topic.is_active():
            messages.error(request, 'This topic is no longer active.')
            return redirect('topics')

        # Get form data
        form_data = {}
        for field in topic.form_fields.filter(is_active=True).select_related('field'):
            field_name = field.field.name
            value = request.POST.get(field_name)
            
            # Validate the field
            is_valid, error = field.validate_submission(value)
            if not is_valid:
                messages.error(request, f"Error in {field.field.label}: {error}")
                return redirect('submit_topic_view', topic_id=topic_id)
            
            form_data[field_name] = value

        # Create form submission
        FormSubmission.objects.create(
            topic=topic,
            submitted_by=request.user,
            submitted_by_type='User',
            data=form_data,
            status='pending',
            created_at=timezone.now()
        )

        messages.success(request, 'Your submission has been received and is pending review.')
        return redirect('topics')

