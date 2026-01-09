from django import forms
from .models import Job, JobFormField, JobRequirement

class JobInitializationForm(forms.ModelForm):
    class Meta:
        model = Job
        fields = [
            'title',
            'description',
            'job_type',
            'experience_level',
            'location',
            'salary_min',
            'salary_max',
            'is_remote',
            'application_deadline',
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'application_deadline': forms.DateInput(attrs={'type': 'date'}),
        } 

class JobRequirementForm(forms.ModelForm):
    class Meta:
        model = JobRequirement
        fields = ['requirement_type', 'title', 'description', 'priority', 'years_of_experience', 'order']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
            'years_of_experience': forms.NumberInput(attrs={'min': 0}),
            'order': forms.NumberInput(attrs={'min': 0}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Add Bootstrap classes to all fields
        for field_name, field in self.fields.items():
            field.widget.attrs['class'] = 'form-control bg-gray-700 border-gray-600 text-white'
            if field_name == 'description':
                field.widget.attrs['class'] += ' h-24' 