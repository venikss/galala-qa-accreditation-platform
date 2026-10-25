import uuid
from django.db import models

class Record(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        abstract = True

class ImmutableRecord(Record):
    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValueError('Immutable records cannot be changed')
        return super().save(*args, **kwargs)
    def delete(self, *args, **kwargs):
        raise ValueError('Immutable records cannot be deleted')
    class Meta:
        abstract = True
