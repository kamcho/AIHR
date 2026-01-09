from django.contrib import admin
from .models import RequirementScore, ApplicationEvaluation
# Register your models here.
admin.site.register(ApplicationEvaluation)
admin.site.register(RequirementScore)