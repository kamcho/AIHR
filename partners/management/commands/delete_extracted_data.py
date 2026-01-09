from django.core.management.base import BaseCommand
from api.models import ExtractedApplicationData

class Command(BaseCommand):
    help = 'Deletes all ExtractedApplicationData records'

    def handle(self, *args, **options):
        count = ExtractedApplicationData.objects.count()
        ExtractedApplicationData.objects.all().delete()
        self.stdout.write(self.style.SUCCESS(f'Successfully deleted {count} ExtractedApplicationData records')) 