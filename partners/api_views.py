from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from .models import JobApplication
from api.models import ExtractedApplicationData
from api.services import ApplicationProcessingService

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def bulk_extract_applications(request):
    """Extract data from multiple applications."""
    try:
        application_ids = request.data.get('application_ids', [])
        if not application_ids:
            return Response({'success': False, 'message': 'No applications selected'}, status=400)

        # Verify all applications belong to the user's company
        applications = JobApplication.objects.filter(
            id__in=application_ids,
            job__partner=request.user.company
        )

        if not applications.exists():
            return Response({'success': False, 'message': 'No valid applications found'}, status=400)

        # Use the ApplicationProcessingService to process applications
        processing_service = ApplicationProcessingService()
        results = processing_service.process_multiple_applications(application_ids)

        # Count successful extractions
        successful_count = sum(1 for result in results if result.get('success', False))

        return Response({
            'success': True,
            'message': f'Successfully processed {successful_count} applications',
            'results': results
        })

    except Exception as e:
        return Response({
            'success': False,
            'message': str(e)
        }, status=500) 