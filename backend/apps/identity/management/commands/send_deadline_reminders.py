from django.core.management.base import BaseCommand
from backend.apps.identity.notifications import generate_deadline_reminders
class Command(BaseCommand):
    help='Create scoped, deduplicated due-soon and overdue notifications.'
    def handle(self,*args,**options):self.stdout.write(f'Created {generate_deadline_reminders()} deadline notifications.')
