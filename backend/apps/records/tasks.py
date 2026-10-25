"""Durable document intake retries through existing Celery infrastructure."""
import logging
from celery import shared_task
from django.db.models import Q
from django.utils import timezone
logger=logging.getLogger(__name__)

def dispatch_document_intake(item_id):
    try:
        extract_document.apply_async(args=[str(item_id)],retry=False);return True
    except Exception:
        logger.warning('Intake broker unavailable; queued preview retained for reconciliation.');return False

@shared_task(name='backend.apps.records.tasks.extract_document',acks_late=True,ignore_result=True,soft_time_limit=45,time_limit=60)
def extract_document(item_id):
    from .document_intake import extract
    extract(item_id)

@shared_task(name='backend.apps.records.tasks.recover_document_intakes',ignore_result=True)
def recover_document_intakes():
    from .models import DocumentIntake
    rows=DocumentIntake.objects.filter(status__in=('queued','running'),attempts__lt=3,expires_at__gt=timezone.now()).filter(Q(lease_until__isnull=True)|Q(lease_until__lte=timezone.now())).order_by('created_at').values_list('pk',flat=True)[:50]
    return sum(dispatch_document_intake(str(key)) for key in rows)
