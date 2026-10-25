"""Preview or copy legacy records without rewriting their original study."""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand,CommandError
from django.db import transaction
from backend.apps.records.models import RecordWorkspace
from backend.apps.records.migration import import_study_record
from backend.apps.studies.models import Study

class Command(BaseCommand):
    help='Preview legacy record promotion; --apply creates reusable drafts. Original studies remain unchanged.'
    def add_arguments(self,parser):
        parser.add_argument('--workspace',required=True)
        parser.add_argument('--study',required=True)
        parser.add_argument('--user',required=True)
        parser.add_argument('--apply',action='store_true')
        parser.add_argument('--resource',action='append',choices=['evidence','courses','datasets','kpis','surveys','actions'],help='Limit the copy to these record types; repeat as needed.')
        parser.add_argument('--record',action='append',help='Limit the copy to these source UUIDs; repeat as needed. Dependencies are copied automatically.')
    def handle(self,*args,**options):
        from rest_framework.exceptions import APIException
        try:
            workspace=RecordWorkspace.objects.get(pk=options['workspace']);study=Study.objects.get(pk=options['study'])
            user=get_user_model().objects.get(username=options['user'])
            count=0
            with transaction.atomic():
                found=set()
                for resource in options['resource'] or ('evidence','courses','datasets','kpis','surveys','actions'):
                    for row in getattr(study,resource).all():
                        if options['record'] and str(row.pk) not in options['record']:continue
                        found.add(str(row.pk))
                        import_study_record(workspace,resource,row.pk,user);count+=1
                if options['record'] and set(options['record'])-found:raise CommandError('A requested record was not found in this study and resource selection.')
                if not options['apply']:transaction.set_rollback(True)
            self.stdout.write(f'{"Imported" if options["apply"] else "Previewed"} {count} source records. Original studies and snapshots preserved; copied records require independent review.')
        except (APIException,ValueError,Study.DoesNotExist,RecordWorkspace.DoesNotExist,get_user_model().DoesNotExist) as exc:
            raise CommandError(str(exc)) from exc
