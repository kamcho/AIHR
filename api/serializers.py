from rest_framework import serializers
from .models import ApplicationEvaluation, RequirementScore, JobApplication

class JobApplicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobApplication
        fields = [
            'id',
            'job',
            'applicant',
            'cv_file',
            'cover_letter_file',
            'status',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']

class RequirementScoreSerializer(serializers.ModelSerializer):
    requirement_title = serializers.CharField(source='requirement.title', read_only=True)
    requirement_type = serializers.CharField(source='requirement.get_requirement_type_display', read_only=True)
    requirement_priority = serializers.CharField(source='requirement.get_priority_display', read_only=True)
    
    class Meta:
        model = RequirementScore
        fields = [
            'id',
            'requirement_title',
            'requirement_type',
            'requirement_priority',
            'score',
            'explanation'
        ]

class ApplicationEvaluationSerializer(serializers.ModelSerializer):
    job_title = serializers.CharField(source='job.title', read_only=True)
    requirement_scores = RequirementScoreSerializer(many=True, read_only=True)
    
    class Meta:
        model = ApplicationEvaluation
        fields = [
            'id',
            'job_title',
            'total_score',
            'evaluation_date',
            'requirement_scores'
        ]
        read_only_fields = ['total_score', 'evaluation_date'] 