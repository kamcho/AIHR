from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.utils.text import slugify
from django.utils import timezone
import cv2
import numpy as np
from django.core.files.storage import default_storage


class MyUserManager(BaseUserManager):
    def create_user(self, id_number, password=None, **extra_fields):
        if not id_number:
            raise ValueError(_('The ID Number field must be set'))
        user = self.model(id_number=id_number, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, id_number, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError(_('Superuser must have is_staff=True.'))
        if extra_fields.get('is_superuser') is not True:
            raise ValueError(_('Superuser must have is_superuser=True.'))
        return self.create_user(id_number, password, **extra_fields)
class Partner(models.Model):
    name = models.CharField(max_length=255)
    display_name = models.CharField(max_length=255)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20)
    phone2 = models.CharField(max_length=20, null=True, blank=True)
    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    zip_code = models.CharField(max_length=10)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name
class MyUser(AbstractUser):
    username = None  # Disable username field
    id_number = models.CharField(_('ID Number'), max_length=50, unique=True)
    
    ROLE_CHOICES = [
        ('Admin', 'Admin'),
        ('Supervisor', 'Supervisor'),
        ('Partner', 'Partner'),
        ('Applicants', 'Citizen'),
    ]
    role = models.CharField(
        _('Role'),
        max_length=20,
        choices=ROLE_CHOICES,
        default='Citizen',
        help_text=_('User role in the system')
    )
    
    # Fix related_name clashes
    groups = models.ManyToManyField(
        'auth.Group',
        verbose_name=_('groups'),
        blank=True,
        help_text=_(
            'The groups this user belongs to. A user will get all permissions '
            'granted to each of their groups.'
        ),
        related_name='myuser_set',
        related_query_name='myuser'
    )
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        verbose_name=_('user permissions'),
        blank=True,
        help_text=_('Specific permissions for this user.'),
        related_name='myuser_set',
        related_query_name='myuser'
    )
    company = models.ForeignKey(Partner, on_delete=models.CASCADE, null=True, blank=True)   
    USERNAME_FIELD = 'id_number'
    REQUIRED_FIELDS = []

    objects = MyUserManager()

    def __str__(self):
        return self.id_number

class PersonalProfile(models.Model):
    user = models.OneToOneField(
        MyUser, 
        on_delete=models.CASCADE, 
        related_name='profile',
        error_messages={
            'unique': 'A profile already exists for this user.',
            'invalid': 'Invalid user ID.',
        }
    )
    first_name = models.CharField(max_length=100, blank=True, null=True)
    last_name = models.CharField(max_length=100, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    city = models.CharField(max_length=100, blank=True, null=True)
    state = models.CharField(max_length=100, blank=True, null=True)
    zip_code = models.CharField(max_length=20, blank=True, null=True)
    gender = models.CharField(
        max_length=1,
        choices=[('M', 'Male'), ('F', 'Female'), ('O', 'Other')],
        default='O'
    )
    location = models.CharField(max_length=255, blank=True, null=True)
    date_of_birth = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.get_full_name()}'s Profile"

    def save(self, *args, **kwargs):
        # Verify user exists
        if not self.user_id or not MyUser.objects.filter(id=self.user_id).exists():
            raise ValueError("Invalid user ID. The user must exist in the database.")
            
        # If first_name and last_name are not set, copy from user
        if not self.first_name and self.user.first_name:
            self.first_name = self.user.first_name
        if not self.last_name and self.user.last_name:
            self.last_name = self.user.last_name
            
        # Check if profile already exists for this user
        if not self.pk and PersonalProfile.objects.filter(user=self.user).exists():
            raise ValueError("A profile already exists for this user.")
            
        super().save(*args, **kwargs)

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}"

    def get_age(self):
        if self.date_of_birth:
            today = timezone.now().date()
            return today.year - self.date_of_birth.year - ((today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day))
        return None

class PublicParticipationTopic(models.Model):
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('published', 'Published'),
        ('closed', 'Closed'),
        ('archived', 'Archived'),
    ]

    CATEGORY_CHOICES = [
        ('legislation', 'Legislation'),
        ('policy', 'Policy'),
        ('project', 'Project'),
        ('budget', 'Budget'),
        ('other', 'Other'),
    ]

    title = models.CharField(_('Title'), max_length=200)
    slug = models.SlugField(_('Slug'), max_length=200, unique=True)
    description = models.TextField(_('Description'))
    category = models.CharField(_('Category'), max_length=20, choices=CATEGORY_CHOICES)
    status = models.CharField(_('Status'), max_length=20, choices=STATUS_CHOICES, default='draft')
    google_form_id = models.CharField(_('Google Form ID'), max_length=100, blank=True, null=True, help_text='ID of the associated Google Form')
    
    # Important dates
    start_date = models.DateTimeField(_('Start Date'))
    end_date = models.DateTimeField(_('End Date'))
    published_at = models.DateTimeField(_('Published At'), null=True, blank=True)
    closed_at = models.DateTimeField(_('Closed At'), null=True, blank=True)
    
    # Additional information
    reference_number = models.CharField(_('Reference Number'), max_length=50, unique=True)
    department = models.CharField(_('Department'), max_length=100)
    contact_person = models.CharField(_('Contact Person'), max_length=100)
    contact_email = models.EmailField(_('Contact Email'))
    contact_phone = models.CharField(_('Contact Phone'), max_length=20)
    
    # Related documents
    supporting_documents = models.FileField(_('Supporting Documents'), upload_to='topics/documents/%Y/%m/%d/', blank=True, null=True)
    
    # Metadata
    created_by = models.ForeignKey(MyUser, on_delete=models.SET_NULL, null=True, related_name='created_topics')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Participation statistics
    total_submissions = models.IntegerField(_('Total Submissions'), default=0)
    total_views = models.IntegerField(_('Total Views'), default=0)

    # Allowed users list
    allowed_list = models.ManyToManyField(
        MyUser,
        related_name='allowed_topics',
        blank=True,
        help_text=_('Users who are allowed to participate in this topic')
    )
    
    class Meta:
        verbose_name = _('Public Participation Topic')
        verbose_name_plural = _('Public Participation Topics')
        ordering = ['-created_at']
        permissions = [
            ("can_manage_topics", "Can manage public participation topics"),
            ("can_view_statistics", "Can view participation statistics"),
        ]

    def __str__(self):
        return f"{self.reference_number} - {self.title}"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    def is_active(self):
        now = timezone.now()
        return (self.status == 'published' and 
                self.start_date <= now <= self.end_date)

    def get_remaining_days(self):
        if not self.is_active():
            return 0
        return (self.end_date - timezone.now()).days

    def get_participation_rate(self):
        # This could be enhanced based on your specific requirements
        return (self.total_submissions / self.total_views * 100) if self.total_views > 0 else 0

    def is_user_allowed(self, user):
        """Check if a user is allowed to participate in this topic"""
        return self.allowed_list.filter(id=user.id).exists()

class UploadedPicture(models.Model):
    uploaded_by = models.ForeignKey(MyUser, on_delete=models.CASCADE, related_name='uploaded_pictures')
    image = models.ImageField(upload_to='uploads/pictures/', null=True, blank=True)
    description = models.TextField(blank=True, null=True)
    uploaded_at = models.DateTimeField(auto_created=True)
    is_verified = models.BooleanField(default=False)
    verified_by = models.ForeignKey(MyUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='verified_pictures')
    verified_at = models.DateTimeField(null=True, blank=True)
    topic = models.ForeignKey(PublicParticipationTopic, on_delete=models.CASCADE, related_name='uploaded_pictures', null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pending Review'),
            ('flagged', 'Flagged'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected')
        ],
        default='pending'
    )
    review_notes = models.TextField(blank=True, null=True)
    is_processed = models.BooleanField(default=False)
    status_boolean = models.BooleanField(default=False)
    active = models.BooleanField(default=False)

    class Meta:
        verbose_name = _('Uploaded Picture')
        verbose_name_plural = _('Uploaded Pictures')
        permissions = [
            ("can_capture_pictures", "Can capture and upload pictures"),
            ("can_verify_pictures", "Can verify uploaded pictures"),
        ]

    def __str__(self):
        return f"Picture uploaded by {self.uploaded_by.get_full_name()} on {self.uploaded_at}"

    def check_blur(self, threshold=100):
        """
        Check if the image is blurred using Laplacian variance.
        Args:
            threshold (int): The threshold value to determine if an image is blurred.
                           Lower values mean stricter blur detection.
        Returns:
            bool: True if the image is blurred, False otherwise
        """
        try:
            # Read the image from storage
            image_path = default_storage.path(self.image.name)
            img = cv2.imread(image_path)
            
            if img is None:
                return False
                
            # Convert to grayscale
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # Calculate Laplacian variance
            laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
            
            # If variance is less than threshold, image is considered blurred
            is_blurred = laplacian_var < threshold
            
            if is_blurred:
                self.status = 'rejected'
                self.review_notes = 'Image rejected due to blur detection'
                self.is_processed = True
                self.save()
            
            return is_blurred
            
        except Exception as e:
            # Log the error and return False
            print(f"Error checking blur: {str(e)}")
            return False

    def save(self, *args, **kwargs):
        if not self.image:
            self.image = 'uploads/pictures/ugly.PNG'
        super().save(*args, **kwargs)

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

class TopicFormField(models.Model):
    topic = models.ForeignKey(PublicParticipationTopic, on_delete=models.CASCADE, related_name='form_fields')
    field = models.ForeignKey(FormField, on_delete=models.CASCADE)
    required = models.BooleanField(default=True)
    order = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)
    default_value = models.TextField(blank=True, null=True)
    validation_rules = models.JSONField(blank=True, null=True, help_text="Store validation rules as JSON object")
    options = models.JSONField(blank=True, null=True, help_text="For select/radio/checkbox fields, store options as JSON array")
    google_question_id = models.CharField(max_length=100, blank=True, null=True, help_text='ID of the question in Google Form')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order']
        unique_together = ['topic', 'field']

    def __str__(self):
        return f"{self.field.label} in {self.topic.title}"

    def validate_submission(self, value):
        """Validate a submitted value against the field's rules"""
        if self.required and not value:
            return False, "This field is required"
        
        if not value:  # Skip validation for empty non-required fields
            return True, None

        # Type validation
        try:
            if self.field.field_type == 'number':
                float(value)
            elif self.field.field_type == 'date':
                from datetime import datetime
                datetime.strptime(value, '%Y-%m-%d')
        except (ValueError, TypeError):
            return False, f"Invalid {self.field.field_type} format"

        # Custom validation rules
        if self.validation_rules:
            # Add your custom validation logic here
            pass

        return True, None

class FormSubmission(models.Model):
    SUBMISSION_SOURCE_CHOICES = [
        ('AI', 'AI'),
        ('User', 'User'),
        ('GoogleForms', 'Google Forms'),
        ('WebSite', 'Web Site'),
        ('SMS', 'SMS'),
    ]

    topic = models.ForeignKey(PublicParticipationTopic, on_delete=models.CASCADE, related_name='submissions')
    submitted_by = models.ForeignKey(MyUser, on_delete=models.CASCADE, related_name='form_submissions')
    submitted_by_type = models.CharField(
        max_length=20,
        choices=SUBMISSION_SOURCE_CHOICES,
        default='User',
        help_text="Source of the form submission"
    )
    data = models.JSONField(help_text="Store form submission data as JSON object")
    status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pending Review'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected')
        ],
        default='pending'
    )
    review_notes = models.TextField(blank=True, null=True)
    reviewed_by = models.ForeignKey(
        MyUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_submissions'
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField()
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ['topic', 'submitted_by']

    def __str__(self):
        return f"Submission by {self.submitted_by.get_full_name()} for {self.topic.title} via {self.get_submitted_by_type_display()}"

    def validate_submission(self):
        """Validate the entire submission against all field rules"""
        errors = {}
        form_fields = self.topic.form_fields.filter(is_active=True)
        
        for field in form_fields:
            value = self.data.get(field.field.name)
            is_valid, error_message = field.validate_submission(value)
            if not is_valid:
                errors[field.field.name] = error_message
        
        return len(errors) == 0, errors

class GoogleFormResponse(models.Model):
    form_id = models.CharField(max_length=100)
    response_id = models.CharField(max_length=100, unique=True)
    respondent_email = models.EmailField(null=True, blank=True)
    submission_time = models.DateTimeField()
    answers = models.JSONField()  # Store all answers in JSON format
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Google Form Response'
        verbose_name_plural = 'Google Form Responses'
        ordering = ['-submission_time']

    def __str__(self):
        return f"Response {self.response_id} - {self.submission_time}"