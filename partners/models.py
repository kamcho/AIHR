from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from users.models import MyUser, Partner
from django.utils import timezone
from django.conf import settings

# Create your models here.

    

class FormField(models.Model):
    FIELD_TYPES = [
        ('text', 'Text'),
        ('number', 'Number'),
        ('date', 'Date'),
        ('file', 'File'),
        ('select', 'Select'),
        ('radio', 'Radio'),
        ('checkbox', 'Checkbox'),
        ('textarea', 'Text Area'),
    ]

    name = models.CharField(max_length=100)
    label = models.CharField(max_length=200)
    field_type = models.CharField(max_length=20, choices=FIELD_TYPES)
    help_text = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f"{self.label} ({self.get_field_type_display()})"


class Job(models.Model):
    JOB_TYPE_CHOICES = [
        ('FULL_TIME', 'Full Time'),
        ('PART_TIME', 'Part Time'),
        ('CONTRACT', 'Contract'),
        ('INTERNSHIP', 'Internship'),
    ]

    EXPERIENCE_LEVEL_CHOICES = [
        ('ENTRY', 'Entry Level'),
        ('MID', 'Mid Level'),
        ('SENIOR', 'Senior Level'),
        ('EXECUTIVE', 'Executive Level'),
    ]

    partner = models.ForeignKey(Partner, on_delete=models.CASCADE, related_name='jobs')
    title = models.CharField(max_length=200)
    description = models.TextField()
    job_type = models.CharField(max_length=20, choices=JOB_TYPE_CHOICES)
    experience_level = models.CharField(max_length=20, choices=EXPERIENCE_LEVEL_CHOICES)
    location = models.CharField(max_length=200)
    salary_min = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    salary_max = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    is_remote = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    application_deadline = models.DateField(null=True, blank=True)
    google_form_id = models.CharField(max_length=100, null=True, blank=True, help_text="Google Form ID for this job's application form")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title

class JobRequirement(models.Model):
    REQUIREMENT_TYPE_CHOICES = [
        ('EDUCATION', 'Education'),
        ('EXPERIENCE', 'Experience'),
        ('SKILL', 'Skill'),
        ('CERTIFICATION', 'Certification'),
        ('LANGUAGE', 'Language'),
        ('OTHER', 'Other'),
    ]

    PRIORITY_CHOICES = [
        ('REQUIRED', 'Required'),
        ('PREFERRED', 'Preferred'),
        ('NICE_TO_HAVE', 'Nice to Have'),
    ]

    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='requirements')
    requirement_type = models.CharField(max_length=20, choices=REQUIREMENT_TYPE_CHOICES)
    title = models.CharField(max_length=200)
    description = models.TextField()
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='REQUIRED')
    years_of_experience = models.PositiveIntegerField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order', 'priority', 'created_at']
        unique_together = ['job', 'title']

    def __str__(self):
        return f"{self.get_requirement_type_display()}: {self.title} ({self.get_priority_display()})"

class JobFormField(models.Model):
    FIELD_TYPES = [
        ('text', 'Text'),
        ('number', 'Number'),
        ('date', 'Date'),
        ('file', 'File'),
        ('select', 'Select'),
        ('radio', 'Radio'),
        ('checkbox', 'Checkbox'),
        ('textarea', 'Text Area'),
        ('email', 'Email'),
        ('phone', 'Phone'),
        ('url', 'URL'),
    ]
    is_id_number = models.BooleanField(default=False)
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='form_fields')
    name = models.CharField(max_length=100, help_text="Internal field name (e.g., 'first_name', 'resume')")
    label = models.CharField(max_length=200, help_text="Display label for the field")
    field_type = models.CharField(max_length=20, choices=FIELD_TYPES)
    help_text = models.TextField(blank=True, null=True, help_text="Additional help text to display below the field")
    required = models.BooleanField(default=True)
    order = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)
    validation_rules = models.JSONField(blank=True, null=True, help_text="JSON object containing validation rules")
    options = models.JSONField(blank=True, null=True, help_text="For select/radio/checkbox fields, store options as JSON array")
    default_value = models.TextField(blank=True, null=True)
    google_question_id = models.CharField(max_length=100, null=True, blank=True, help_text="Google Form question ID for this field")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order']
        unique_together = ['job', 'name']

    def __str__(self):
        return f"{self.label} ({self.get_field_type_display()})"

    def validate_value(self, value):
        """Validate a submitted value against the field's rules"""
        if self.required and not value:
            return False, "This field is required"
        
        if not value:  # Skip validation for empty non-required fields
            return True, None

        # Type validation
        try:
            if self.field_type == 'number':
                float(value)
            elif self.field_type == 'date':
                from datetime import datetime
                datetime.strptime(value, '%Y-%m-%d')
            elif self.field_type == 'email':
                from django.core.validators import validate_email
                validate_email(value)
            elif self.field_type == 'phone':
                import re
                if not re.match(r'^\+?1?\d{9,15}$', value):
                    raise ValueError("Invalid phone number format")
            elif self.field_type == 'url':
                from django.core.validators import URLValidator
                URLValidator()(value)
        except (ValueError, TypeError) as e:
            return False, str(e)

        # Custom validation rules
        if self.validation_rules:
            # Add your custom validation logic here
            pass

        return True, None

class JobApplication(models.Model):
    STATUS_CHOICES = [
        ('SUBMITTED', 'Submitted'),
        ('UNDER_REVIEW', 'Under Review'),
        ('SHORTLISTED', 'Shortlisted'),
        ('REJECTED', 'Rejected'),
        ('HIRED', 'Hired'),
    ]

    SUBMITTED_BY_CHOICES = [
        ('GOOGLE_FORMS', 'Google Forms'),
        ('SYSTEM', 'System'),
    ]

    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='applications')
    id_number = models.CharField(max_length=50, unique=True)
    response_id = models.CharField(max_length=100, unique=True, null=True, blank=True)
    submitted_by = models.CharField(max_length=20, choices=SUBMITTED_BY_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='SUBMITTED')
    data = models.JSONField()
    resume = models.FileField(upload_to='resumes/', null=True, blank=True)
    cover_letter = models.FileField(upload_to='cover_letters/', null=True, blank=True)
    ai_processed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    processed_by = models.ForeignKey('users.MyUser', null=True, on_delete=models.CASCADE)
    rejection_reason = models.TextField(blank=True, null=True)
    interview_date = models.DateTimeField(null=True, blank=True)
    interview_notes = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ['job', 'id_number']

    def __str__(self):
        return f"{self.id_number} - {self.job.title}"

    def submit(self):
        """Submit the application"""
        if self.status == 'DRAFT':
            self.status = 'SUBMITTED'
            self.submitted_at = timezone.now()
            self.save()

    def update_status(self, new_status):
        """Update the application status"""
        if new_status in dict(self.STATUS_CHOICES):
            self.status = new_status
            self.save()

