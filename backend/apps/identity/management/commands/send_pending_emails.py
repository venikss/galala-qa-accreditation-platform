from django.core.management.base import BaseCommand
from django.db.models import Q
from django.utils import timezone
from backend.apps.identity.models import EmailDelivery
from backend.apps.identity.tasks import deliver_email
class Command(BaseCommand):
    help='Deliver up to 100 eligible private outbox messages using the configured email backend.'
    def handle(self,*args,**options):
        ids=list(EmailDelivery.objects.filter(status__in=['queued','failed'],attempts__lt=5).filter(Q(next_attempt_at__isnull=True)|Q(next_attempt_at__lte=timezone.now())).values_list('pk',flat=True)[:100])
        for id in ids:deliver_email(str(id))
        self.stdout.write(f'Processed {len(ids)} eligible outbox messages.')
