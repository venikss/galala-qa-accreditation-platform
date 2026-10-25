"""Explicitly destructive local development reset; never runs during startup."""
import os
import shutil
from pathlib import Path
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import BaseCommand, CommandError, call_command
from django.db import connection, transaction


class Command(BaseCommand):
    help = 'Erase local application data and private media, preserving the configured administrator login.'

    def add_arguments(self, parser):
        parser.add_argument('--confirm-local-reset', action='store_true')

    def handle(self, *args, **options):
        database = settings.DATABASES['default']
        media = Path(settings.MEDIA_ROOT).resolve()
        if not options['confirm_local_reset']:
            raise CommandError('Explicit --confirm-local-reset is required.')
        if not settings.DEBUG or connection.vendor != 'postgresql' or database.get('HOST') != 'db' or database.get('NAME') != 'galala' or media != Path('/app/media'):
            raise CommandError('This command is restricted to this project local Docker development database/media.')
        username = os.environ.get('GALALA_ADMIN_USERNAME')
        model = get_user_model()
        admin = model.objects.filter(username=username, is_superuser=True, is_active=True).first()
        if admin is None:
            raise CommandError('The configured active administrator must exist before reset.')
        # Preserve the hash, never print it or the environment password. Sessions
        # and all other users are removed along with application records.
        preserved = {field.attname: getattr(admin, field.attname) for field in model._meta.concrete_fields}
        with transaction.atomic():
            call_command('flush', interactive=False, verbosity=0)
            model.objects.create(**preserved)
            call_command('seed_platform', verbosity=0)
        for child in media.iterdir():
            if child.is_symlink() or child.is_file():
                child.unlink()
            elif child.is_dir():
                shutil.rmtree(child)
        self.stdout.write('Local application records, sessions, other accounts and private media removed. Configured administrator and source templates retained.')
