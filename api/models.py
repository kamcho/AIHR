from django.db import models
from django.conf import settings
from partners.models import Job, JobRequirement, JobApplication
from django.core.validators import MinValueValidator, MaxValueValidator

class ExtractedApplicationData(models.Model):
    """Stores extracted text data from CV and cover letter."""
    application = models.OneToOneField(JobApplication, on_delete=models.CASCADE, related_name='extracted_data')
    
    # CV Data
    cv_raw_text = models.TextField(blank=True, null=True)
    cv_personal_info = models.JSONField(default=dict, help_text="Extracted personal information from CV", blank=True)
    cv_education = models.JSONField(default=list, help_text="Extracted education history from CV", blank=True)
    cv_experience = models.JSONField(default=list, help_text="Extracted work experience from CV", blank=True)
    cv_skills = models.JSONField(default=list, help_text="Extracted skills from CV", blank=True)
    cv_languages = models.JSONField(default=list, help_text="Extracted language proficiencies from CV", blank=True)
    cv_certifications = models.JSONField(
        default=list,
        blank=True,
        help_text="Extracted certifications from CV. Format: [{'name': 'cert_name', 'issuer': 'issuer_name', 'date': 'issue_date', 'expiry': 'expiry_date'}]"
    )
    
    # Cover Letter Data
    cover_letter_text = models.TextField(blank=True, null=True)
    
    # Metadata
    extraction_date = models.DateTimeField(auto_now_add=True)
    extraction_status = models.CharField(
        max_length=20,
        choices=[
            ('PENDING', 'Pending'),
            ('SUCCESS', 'Success'),
            ('FAILED', 'Failed')
        ],
        default='PENDING'
    )
    extraction_error = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"Extracted data for {self.application}"

class ApplicationEvaluation(models.Model):
    """Stores AI evaluation results for a job application."""
    application = models.OneToOneField(JobApplication, on_delete=models.CASCADE, related_name='evaluation')
    extracted_data = models.OneToOneField(ExtractedApplicationData, on_delete=models.CASCADE, related_name='evaluation')
    
    # Overall Scores
    overall_score = models.DecimalField(
        max_digits=5, 
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        default=0
    )
    cv_score = models.DecimalField(
        max_digits=5, 
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        default=0
    )
    cover_letter_score = models.DecimalField(
        max_digits=5, 
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        default=0
    )
    
    # Detailed Evaluation
    requirement_scores = models.JSONField(
        default=dict,
        help_text="Scores for each job requirement",
        blank=True
    )
    skill_match_score = models.DecimalField(
        max_digits=5, 
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        default=0
    )
    experience_match_score = models.DecimalField(
        max_digits=5, 
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        default=0
    )
    
    # AI Analysis
    strengths = models.JSONField(default=list, help_text="List of candidate's strengths", blank=True)
    weaknesses = models.JSONField(default=list, help_text="List of candidate's weaknesses", blank=True)
    improvement_suggestions = models.JSONField(default=list, help_text="Suggestions for improvement", blank=True)
    
    # Evaluation Details
    evaluation_date = models.DateTimeField(auto_now_add=True)
    evaluation_status = models.CharField(
        max_length=20,
        choices=[
            ('PENDING', 'Pending'),
            ('IN_PROGRESS', 'In Progress'),
            ('COMPLETED', 'Completed'),
            ('FAILED', 'Failed')
        ],
        default='PENDING'
    )
    evaluation_error = models.TextField(blank=True, null=True)
    ai_model_used = models.CharField(max_length=50, default='gpt-4')
    evaluation_metadata = models.JSONField(default=dict, help_text="Additional metadata about the evaluation", blank=True)
    
    # New fields for extracted data
    extracted_cv_data = models.JSONField(null=True, blank=True)
    extracted_cover_letter_data = models.JSONField(null=True, blank=True)
    
    def __str__(self):
        return f"Evaluation for {self.application}"

    class Meta:
        ordering = ['-evaluation_date']

class RequirementScore(models.Model):
    """Detailed scores for individual job requirements."""
    evaluation = models.ForeignKey(ApplicationEvaluation, on_delete=models.CASCADE, related_name='detailed_requirement_scores')
    requirement = models.ForeignKey(JobRequirement, on_delete=models.CASCADE)
    
    score = models.DecimalField(
        max_digits=5, 
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    explanation = models.TextField()
    matched_skills = models.JSONField(default=list, help_text="Skills that match this requirement", blank=True)
    matched_experience = models.JSONField(default=list, help_text="Experience that matches this requirement", blank=True)
    
    class Meta:
        unique_together = ['evaluation', 'requirement']
        
    def __str__(self):
        return f"Score for {self.requirement.title}: {self.score}"
