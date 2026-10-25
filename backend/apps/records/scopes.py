from django.utils import timezone
from backend.apps.records.models import RecordWorkspace
from backend.apps.studies.models import Study


def scope_of(obj):
    return obj.workspace if getattr(obj,'workspace_id',None) else obj.study


def owner_filter(scope, prefix=''):
    return {prefix+('workspace' if isinstance(scope,RecordWorkspace) else 'study'):scope}


def lock_scope(scope):
    return (RecordWorkspace if isinstance(scope,RecordWorkspace) else Study).objects.select_for_update().get(pk=scope.pk)


def touch_scope(scope, user, obj, action='updated'):
    from backend.apps.studies.services import touch_study,audit
    if isinstance(scope,RecordWorkspace):
        RecordWorkspace.objects.filter(pk=scope.pk).update(updated_at=timezone.now())
        audit(user,action,obj,detail={'workspace':str(scope.pk)})
    else:
        touch_study(scope,user,obj,action)
