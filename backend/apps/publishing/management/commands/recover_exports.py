from django.core.management.base import BaseCommand
from backend.apps.publishing.tasks import recover_pending_exports


class Command(BaseCommand):
    help = "Requeue interrupted exports and publish durable requests after broker outages."

    def handle(self, *args, **options):
        self.stdout.write(f"Dispatched {recover_pending_exports()} export jobs.")
