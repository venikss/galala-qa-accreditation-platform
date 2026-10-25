from django.db import migrations


def restore_attribution(apps,schema_editor):
    """Recover only the reviewer already recorded by the immutable source decision."""
    Link=apps.get_model('records','StudyRecordLink')
    Review=apps.get_model('records','RecordReview')
    models={'courses':('academics','CourseRecord'),'evidence':('evidence','Evidence'),'datasets':('academics','AcademicDataset'),'kpis':('improvement','KPIObservation'),'actions':('improvement','ImprovementAction'),'surveys':('improvement','SurveySummary')}
    alias=schema_editor.connection.alias
    for link in Link.objects.using(alias).select_related('source').iterator():
        if link.source.resource not in models:continue
        reviewer=Review.objects.using(alias).filter(revision_id=link.source_id,approved=True).order_by('-created_at').values_list('created_by_id',flat=True).first()
        if reviewer:
            model=apps.get_model(*models[link.source.resource])
            model.objects.using(alias).filter(pk=link.target_id,study_id=link.study_id,approved_revision=link.source.number,approved_by__isnull=True).update(approved_by_id=reviewer)


class Migration(migrations.Migration):
    dependencies=[('records','0006_studyrecordlink_active'),('academics','0008_academicdataset_archived_courserecord_archived'),('evidence','0008_evidence_archived'),('improvement','0007_improvementaction_archived_kpiobservation_archived_and_more')]
    operations=[migrations.RunPython(restore_attribution,migrations.RunPython.noop)]
