import openai
from django.conf import settings
from .models import ApplicationEvaluation, RequirementScore, ExtractedApplicationData
from partners.models import JobApplication, JobRequirement
import json
from .utils import extract_text_from_cover_letter, extract_cv_info
import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

class ApplicationDataExtractor:
    """Service class to handle extraction and storage of application data."""
    
    @staticmethod
    def process_application(application: JobApplication) -> ExtractedApplicationData:
        """
        Process a job application by extracting data from CV and cover letter.
        
        Args:
            application: JobApplication instance to process
            
        Returns:
            ExtractedApplicationData instance
        """
        try:
            # Create or get extraction data instance
            extracted_data, created = ExtractedApplicationData.objects.get_or_create(
                application=application
            )
            
            if not created and extracted_data.extraction_status == 'SUCCESS':
                logger.info(f"Data already extracted for application {application.id}")
                return extracted_data
            
            # Update status to indicate processing
            extracted_data.extraction_status = 'PENDING'
            extracted_data.save()
            
            # Extract CV data
            if application.resume:
                cv_info = extract_cv_info(application.resume.path)
                if cv_info:
                    extracted_data.cv_raw_text = cv_info.get('raw_text', '')
                    extracted_data.cv_personal_info = cv_info.get('personal_info', {})
                    extracted_data.cv_education = cv_info.get('education', [])
                    extracted_data.cv_experience = cv_info.get('experience', [])
                    extracted_data.cv_skills = cv_info.get('skills', [])
                    extracted_data.cv_languages = cv_info.get('languages', [])
                    extracted_data.cv_certifications = cv_info.get('certifications', [])
                else:
                    logger.error(f"Failed to extract CV data for application {application.id}")
                    extracted_data.extraction_error = "Failed to extract CV data"
                    extracted_data.extraction_status = 'FAILED'
                    extracted_data.save()
                    return extracted_data
            
            # Extract cover letter data
            if application.cover_letter:
                cover_letter_text = extract_text_from_cover_letter(application.cover_letter.path)
                if cover_letter_text:
                    extracted_data.cover_letter_text = cover_letter_text
                else:
                    logger.error(f"Failed to extract cover letter data for application {application.id}")
                    extracted_data.extraction_error = "Failed to extract cover letter data"
                    extracted_data.extraction_status = 'FAILED'
                    extracted_data.save()
                    return extracted_data
            
            # Mark extraction as successful
            extracted_data.extraction_status = 'SUCCESS'
            extracted_data.save()
            
            logger.info(f"Successfully extracted data for application {application.id}")
            return extracted_data
            
        except Exception as e:
            logger.error(f"Error processing application {application.id}: {str(e)}")
            if extracted_data:
                extracted_data.extraction_error = str(e)
                extracted_data.extraction_status = 'FAILED'
                extracted_data.save()
            raise

    @staticmethod
    def get_extracted_data(application: JobApplication) -> ExtractedApplicationData:
        """
        Get extracted data for an application, processing it if necessary.
        
        Args:
            application: JobApplication instance
            
        Returns:
            ExtractedApplicationData instance
        """
        try:
            extracted_data = ExtractedApplicationData.objects.get(application=application)
            if extracted_data.extraction_status != 'SUCCESS':
                return ApplicationDataExtractor.process_application(application)
            return extracted_data
        except ExtractedApplicationData.DoesNotExist:
            return ApplicationDataExtractor.process_application(application)

class ApplicationEvaluator:
    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def analyze_candidate(self, cv_text: str, cover_letter_text: str, job_requirements: List[str]) -> tuple:
        """
        Analyze a candidate's CV and cover letter against job requirements.
        
        Args:
            cv_text: Extracted text from CV
            cover_letter_text: Extracted text from cover letter
            job_requirements: List of job requirements to check against
            
        Returns:
            Tuple of (matching_requirements, missing_requirements, suggestions)
        """
        try:
            # TODO: Implement actual AI analysis logic
            matching_requirements = []
            missing_requirements = []
            suggestions = []
            
            return matching_requirements, missing_requirements, suggestions
            
        except Exception as e:
            self.logger.error(f"Error analyzing candidate: {e}")
            return [], [], []

class ApplicationProcessingService:
    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def process_application(self, application: JobApplication) -> Dict[str, Any]:
        """
        Process a single application using AI.
        
        Args:
            application: JobApplication instance to process
            
        Returns:
            Dict containing processing results
        """
        evaluation = None
        try:
            # Extract data from CV and cover letter first
            cv_data = self._extract_cv_data(application)
            cover_letter_data = self._extract_cover_letter_data(application)
            
            # Delete existing extracted data if it exists
            ExtractedApplicationData.objects.filter(application=application).delete()
            
            # Create extracted data
            extracted_data = ExtractedApplicationData.objects.create(
                application=application,
                cv_raw_text=cv_data.get('raw_text', '') if cv_data else '',
                cv_personal_info=cv_data.get('personal_info', {}) if cv_data else {},
                cv_education=cv_data.get('education', []) if cv_data else [],
                cv_experience=cv_data.get('experience', []) if cv_data else [],
                cv_skills=cv_data.get('skills', []) if cv_data else [],
                cv_languages=cv_data.get('languages', []) if cv_data else [],
                cv_certifications=cv_data.get('certifications', []) if cv_data else [],
                cover_letter_text=cover_letter_data.get('raw_text', '') if cover_letter_data else '',
                extraction_status='SUCCESS'
            )
            
            # Create or get evaluation
            evaluation, created = ApplicationEvaluation.objects.get_or_create(
                application=application,
                defaults={
                    'evaluation_status': 'IN_PROGRESS',
                    'ai_model_used': 'gpt-4',
                    'extracted_data': extracted_data,
                    'extracted_cv_data': cv_data,
                    'extracted_cover_letter_data': cover_letter_data
                }
            )
            
            if not created:
                evaluation.evaluation_status = 'IN_PROGRESS'
                evaluation.extracted_data = extracted_data
                evaluation.extracted_cv_data = cv_data
                evaluation.extracted_cover_letter_data = cover_letter_data
                evaluation.save()
            
            # Update evaluation status
            evaluation.evaluation_status = 'COMPLETED'
            evaluation.save()
            
            return {
                'success': True,
                'evaluation_id': evaluation.id
            }
            
        except Exception as e:
            print(f"Error processing application {application.id}: {e}")
            if evaluation:
                evaluation.evaluation_status = 'FAILED'
                evaluation.evaluation_error = str(e)
                evaluation.save()
            return {
                'success': False,
                'error': str(e)
            }
    
    def process_multiple_applications(self, application_ids: List[int]) -> List[Dict[str, Any]]:
        """
        Process multiple job applications.
        
        Args:
            application_ids: List of JobApplication IDs to process
            
        Returns:
            List of processing results for each application
        """
        results = []
        for app_id in application_ids:
            try:
                application = JobApplication.objects.get(id=app_id)
                result = self.process_application(application)
                results.append(result)
            except JobApplication.DoesNotExist:
                results.append({
                    'success': False,
                    'application_id': app_id,
                    'error': 'Application not found'
                })
            except Exception as e:
                results.append({
                    'success': False,
                    'application_id': app_id,
                    'error': str(e)
                })
        return results
    
    def _extract_cv_data(self, application: JobApplication) -> Optional[Dict[str, Any]]:
        """Extract data from CV file."""
        if not application.resume:
            return None
            
        try:
            # Get the absolute path of the file
            cv_path = application.resume.path
            cv_info = extract_cv_info(cv_path)
            if not cv_info:
                return {
                    'raw_text': '',
                    'skills': [],
                    'experience': [],
                    'education': [],
                    'languages': [],
                    'certifications': []
                }
            return cv_info
        except Exception as e:
            print(f"Error extracting CV data: {e}")
            return {
                'raw_text': '',
                'skills': [],
                'experience': [],
                'education': [],
                'languages': [],
                'certifications': []
            }
            
    def _extract_cover_letter_data(self, application: JobApplication) -> Optional[Dict[str, Any]]:
        """Extract data from cover letter file."""
        if not application.cover_letter:
            return None
            
        try:
            # Get the absolute path of the file
            cover_letter_path = application.cover_letter.path
            cover_letter_text = extract_text_from_cover_letter(cover_letter_path)
            return {
                'raw_text': cover_letter_text,
                'motivation': '',
                'key_points': []
            }
        except Exception as e:
            print(f"Error extracting cover letter data: {e}")
            return {
                'raw_text': '',
                'motivation': '',
                'key_points': []
            } 