from django.apps import apps
from django.core.management.base import BaseCommand
from django.db import transaction

from website.organization import load_structure, move_team


class Command(BaseCommand):
    help = 'Create the missing parts of the organizational chart. Safe to run again; portal changes are kept.'

    @transaction.atomic
    def handle(self, *args, **options):
        load_structure(apps)
        move_team(apps)
        self.stdout.write(self.style.SUCCESS('Organizational chart is ready.'))
