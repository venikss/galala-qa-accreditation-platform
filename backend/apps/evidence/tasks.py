"""Evidence rows provide a durable scan outbox; unavailable scanners never accept files."""
import logging
from datetime import timedelta
from celery import shared_task
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from .models import EvidenceVersion

logger=logging.getLogger(__name__)
MAX_SCAN_ATTEMPTS=5


def dispatch_scan(version_id):
    try:
        scan_evidence.apply_async(args=[str(version_id)],queue='celery',retry=False)
        return True
    except Exception:
        logger.warning('Evidence scan broker unavailable; pending version retained for reconciliation.')
        return False


@shared_task(name='backend.apps.evidence.tasks.scan_evidence',acks_late=True,ignore_result=True)
def scan_evidence(version_id):
    with transaction.atomic():
        version=EvidenceVersion.objects.select_for_update().filter(pk=version_id).first()
        if not version or version.scan_status in ('accepted','rejected') or version.scan_attempts>=MAX_SCAN_ATTEMPTS:
            return
        now=timezone.now()
        if version.next_scan_at and version.next_scan_at>now:
            return
        # A bounded lease prevents duplicates while the scanner runs outside DB locks.
        version.scan_attempts+=1
        version.next_scan_at=now+timedelta(seconds=60)
        version.save(update_fields=['scan_attempts','next_scan_at','updated_at'])
    from .services import scan_version
    scan_version(version)


@shared_task(name='backend.apps.evidence.tasks.reconcile_pending_scans',ignore_result=True)
def reconcile_pending_scans():
    candidates=EvidenceVersion.objects.filter(scan_status__in=('pending','error'),scan_attempts__lt=MAX_SCAN_ATTEMPTS).filter(Q(next_scan_at__isnull=True)|Q(next_scan_at__lte=timezone.now())).order_by('created_at').values_list('id',flat=True)[:100]
    return sum(dispatch_scan(version_id) for version_id in candidates)
