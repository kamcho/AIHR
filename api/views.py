from django.shortcuts import render
from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404

from partners.models import Job, JobApplication
from .models import ApplicationEvaluation, RequirementScore, ExtractedApplicationData
from .services import ApplicationProcessingService
from .serializers import ApplicationEvaluationSerializer, RequirementScoreSerializer, JobApplicationSerializer
from .tasks import process_single_application, process_multiple_applications, process_pending_applications

# Create your views here.
def basic_auth_login(request):
    return render(request, 'api/login.html')

class ApplicationEvaluationViewSet(viewsets.ModelViewSet):
    queryset = ApplicationEvaluation.objects.all()
    serializer_class = ApplicationEvaluationSerializer

class RequirementScoreViewSet(viewsets.ModelViewSet):
    queryset = RequirementScore.objects.all()
    serializer_class = RequirementScoreSerializer

class JobApplicationViewSet(viewsets.ModelViewSet):
    queryset = JobApplication.objects.all()
    serializer_class = JobApplicationSerializer

    @action(detail=True, methods=['post'])
    def process(self, request, pk=None):
        """Process a single application"""
        application = self.get_object()
        result = process_single_application(application.id)
        
        if result['success']:
            return Response(result, status=status.HTTP_200_OK)
        return Response(result, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'])
    def process_batch(self, request):
        """Process multiple applications"""
        application_ids = request.data.get('application_ids', [])
        if not application_ids:
            return Response({
                'error': 'No application IDs provided'
            }, status=status.HTTP_400_BAD_REQUEST)

        results = process_multiple_applications(application_ids)
        
        return Response({
            'results': results
        }, status=status.HTTP_200_OK)

    @action(detail=False, methods=['post'])
    def process_pending(self, request):
        """Process all pending applications"""
        batch_size = request.data.get('batch_size')
        result = process_pending_applications(batch_size)
        return Response(result, status=status.HTTP_200_OK)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def process_application(request, application_id):
    """
    Process a single application using AI.
    """
    try:
        application = get_object_or_404(JobApplication, id=application_id)
        processing_service = ApplicationProcessingService()
        result = processing_service.process_application(application)
        
        if result['success']:
            return Response({
                'success': True,
                'message': 'Application processed successfully',
                'evaluation_id': result['evaluation_id']
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                'success': False,
                'message': result['error']
            }, status=status.HTTP_400_BAD_REQUEST)
            
    except Exception as e:
        return Response({
            'success': False,
            'message': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def process_multiple_applications(request):
    """
    Process multiple applications using AI.
    """
    try:
        application_ids = request.data.get('application_ids', [])
        if not application_ids:
            return Response({
                'success': False,
                'message': 'No application IDs provided'
            }, status=status.HTTP_400_BAD_REQUEST)
            
        processing_service = ApplicationProcessingService()
        results = processing_service.process_multiple_applications(application_ids)
        
        return Response({
            'success': True,
            'message': f'Processed {len(results)} applications',
            'results': results
        }, status=status.HTTP_200_OK)
            
    except Exception as e:
        return Response({
            'success': False,
            'message': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)