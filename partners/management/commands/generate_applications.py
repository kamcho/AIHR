from django.core.management.base import BaseCommand
from partners.models import Job, JobApplication, JobFormField
from django.utils import timezone
import uuid
import random
from datetime import datetime, timedelta

class Command(BaseCommand):
    help = 'Generates 100 job applications for a specific job'

    def add_arguments(self, parser):
        parser.add_argument('job_id', type=int, help='The ID of the job to create applications for')

    def handle(self, *args, **options):
        job_id = options['job_id']
        
        try:
            job = Job.objects.get(id=job_id)
        except Job.DoesNotExist:
            self.stdout.write(self.style.ERROR(f'Job with ID {job_id} does not exist'))
            return

        # Get form fields for the job
        form_fields = JobFormField.objects.filter(job=job, is_active=True).order_by('order')
        
        if not form_fields.exists():
            self.stdout.write(self.style.ERROR(f'No form fields found for job {job_id}'))
            return

        # Generate sample data for different field types
        def generate_field_value(field):
            if field.field_type == 'text':
                return f"Sample text for {field.name}"
            elif field.field_type == 'number':
                return str(random.randint(1, 100))
            elif field.field_type == 'date':
                return (timezone.now() - timedelta(days=random.randint(0, 365))).strftime('%Y-%m-%d')
            elif field.field_type == 'email':
                return f"sample{random.randint(1, 1000)}@example.com"
            elif field.field_type == 'phone':
                return f"+1{random.randint(1000000000, 9999999999)}"
            elif field.field_type == 'url':
                return f"https://example.com/{field.name}"
            elif field.field_type in ['select', 'radio']:
                options = field.options or ['Option 1', 'Option 2', 'Option 3']
                return random.choice(options)
            elif field.field_type == 'checkbox':
                options = field.options or ['Option 1', 'Option 2', 'Option 3']
                return random.sample(options, random.randint(1, len(options)))
            elif field.field_type == 'textarea':
                return f"Sample text area content for {field.name}\nThis is a multi-line text."
            else:
                return f"Sample value for {field.name}"

        # Generate applications
        applications_created = 0
        statuses = ['SUBMITTED', 'UNDER_REVIEW', 'SHORTLISTED', 'INTERVIEWED', 'OFFERED', 'HIRED', 'REJECTED', 'WITHDRAWN']

        for i in range(100):
            # Generate a unique ID number
            id_number = f"APP-{uuid.uuid4().hex[:8].upper()}"
            
            # Generate a response ID for system applications
            # response_id = f"RESP-{uuid.uuid4().hex[:8].upper()}"
            
            # Generate form data
            form_data = {}
            for field in form_fields:
                form_data[field.id] = generate_field_value(field)

            # Create the application
            application = JobApplication.objects.create(
                job=job,
                id_number=id_number,
                # response_id=response_id,
                submitted_by='SYSTEM',
                status='SUBMITTED',
                data=form_data
            )
            
            applications_created += 1
            self.stdout.write(f'Created application {id_number}')

        self.stdout.write(self.style.SUCCESS(f'Successfully created {applications_created} applications for job {job_id}')) 