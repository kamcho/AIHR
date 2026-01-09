from .services import ApplicationProcessingService
from .models import JobApplication
from typing import List, Optional
import logging

logger = logging.getLogger(__name__)

def process_single_application(application_id: int) -> dict:
    """
    Process a single job application synchronously.
    
    Args:
        application_id: The ID of the JobApplication to process
        
    Returns:
        dict: Processing results including success status and any errors
    """
    try:
        service = ApplicationProcessingService()
        application = JobApplication.objects.get(id=application_id)
        result = service.process_application(application)
        return {
            'success': True,
            'application_id': application_id,
            'result': result
        }
    except JobApplication.DoesNotExist:
        logger.error(f"Application {application_id} not found")
        return {
            'success': False,
            'application_id': application_id,
            'error': 'Application not found'
        }
    except Exception as e:
        logger.error(f"Error processing application {application_id}: {str(e)}")
        return {
            'success': False,
            'application_id': application_id,
            'error': str(e)
        }

def process_multiple_applications(application_ids: List[int]) -> List[dict]:
    """
    Process multiple job applications synchronously.
    
    Args:
        application_ids: List of JobApplication IDs to process
        
    Returns:
        List[dict]: List of processing results for each application
    """
    results = []
    for app_id in application_ids:
        result = process_single_application(app_id)
        results.append({
            'application_id': app_id,
            'result': result
        })
    return results

def process_pending_applications(batch_size: Optional[int] = None) -> dict:
    """
    Process all pending applications in the system synchronously.
    
    Args:
        batch_size: Optional limit on number of applications to process
        
    Returns:
        dict: Summary of processing results
    """
    pending_apps = JobApplication.objects.filter(
        status='pending',
        evaluation__isnull=True
    )
    
    if batch_size:
        pending_apps = pending_apps[:batch_size]
    
    application_ids = list(pending_apps.values_list('id', flat=True))
    
    if not application_ids:
        return {
            'success': True,
            'message': 'No pending applications found',
            'processed_count': 0
        }
    
    results = process_multiple_applications(application_ids)
    
    return {
        'success': True,
        'message': f'Processed {len(application_ids)} applications',
        'processed_count': len(application_ids),
        'results': results
    } 