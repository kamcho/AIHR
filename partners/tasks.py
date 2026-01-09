from celery import shared_task
from .models import JobApplication
import logging

logger = logging.getLogger(__name__)

@shared_task
def extract_application_data(application_id):
    """
    Extract data from a job application's resume and cover letter.
    This is a Celery task that runs asynchronously.
    """
    try:
        application = JobApplication.objects.get(id=application_id)
        
        # TODO: Implement the actual data extraction logic here
        # For now, we'll just mark it as processed
        application.ai_processed = True
        application.save()
        
        logger.info(f"Successfully processed application {application_id}")
        return True
        
    except JobApplication.DoesNotExist:
        logger.error(f"Application {application_id} not found")
        return False
    except Exception as e:
        logger.error(f"Error processing application {application_id}: {str(e)}")
        return False 