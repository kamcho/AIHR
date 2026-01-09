from django.core.management.base import BaseCommand
from partners.models import Job, JobFormField

class Command(BaseCommand):
    help = 'Adds standard form fields to a job'

    def add_arguments(self, parser):
        parser.add_argument('job_id', type=int, help='The ID of the job to add fields to')

    def handle(self, *args, **options):
        job_id = options['job_id']
        
        try:
            job = Job.objects.get(id=job_id)
        except Job.DoesNotExist:
            self.stdout.write(self.style.ERROR(f'Job with ID {job_id} does not exist'))
            return

        # Define standard form fields
        standard_fields = [
            {
                'name': 'first_name',
                'label': 'First Name',
                'field_type': 'text',
                'required': True,
                'help_text': 'Enter your first name',
                'order': 0
            },
            {
                'name': 'last_name',
                'label': 'Last Name',
                'field_type': 'text',
                'required': True,
                'help_text': 'Enter your last name',
                'order': 1
            },
            {
                'name': 'email',
                'label': 'Email Address',
                'field_type': 'email',
                'required': True,
                'help_text': 'Enter your email address',
                'order': 2
            },
            {
                'name': 'phone',
                'label': 'Phone Number',
                'field_type': 'phone',
                'required': True,
                'help_text': 'Enter your phone number',
                'order': 3
            },
            {
                'name': 'experience_years',
                'label': 'Years of Experience',
                'field_type': 'number',
                'required': True,
                'help_text': 'Enter your years of relevant experience',
                'order': 4
            },
            {
                'name': 'current_company',
                'label': 'Current Company',
                'field_type': 'text',
                'required': False,
                'help_text': 'Enter your current company name',
                'order': 5
            },
            {
                'name': 'current_position',
                'label': 'Current Position',
                'field_type': 'text',
                'required': False,
                'help_text': 'Enter your current job title',
                'order': 6
            },
            {
                'name': 'notice_period',
                'label': 'Notice Period',
                'field_type': 'select',
                'required': True,
                'help_text': 'Select your notice period',
                'options': ['Immediate', '15 days', '30 days', '60 days', '90 days'],
                'order': 7
            },
            {
                'name': 'expected_salary',
                'label': 'Expected Salary',
                'field_type': 'number',
                'required': True,
                'help_text': 'Enter your expected annual salary',
                'order': 8
            },
            {
                'name': 'cover_letter',
                'label': 'Cover Letter',
                'field_type': 'textarea',
                'required': False,
                'help_text': 'Write a brief cover letter explaining why you are interested in this position',
                'order': 9
            }
        ]

        # Clear existing fields
        job.form_fields.all().delete()

        # Create new fields
        for field_data in standard_fields:
            JobFormField.objects.create(
                job=job,
                name=field_data['name'],
                label=field_data['label'],
                field_type=field_data['field_type'],
                required=field_data['required'],
                help_text=field_data['help_text'],
                order=field_data['order'],
                options=field_data.get('options', None)
            )
            self.stdout.write(f'Created field: {field_data["label"]}')

        self.stdout.write(self.style.SUCCESS(f'Successfully added {len(standard_fields)} fields to job {job_id}')) 