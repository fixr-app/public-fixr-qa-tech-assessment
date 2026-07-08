from django.core.management.base import BaseCommand

from ticketing.services.seed import reset_and_seed


class Command(BaseCommand):
    help = "Wipe and re-seed the demo event (10x10 seat map, some sold, one held)."

    def handle(self, *args, **options):
        result = reset_and_seed()
        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded event_id={result['event_id']} "
                f"held_order_id={result['held_order_id']}"
            )
        )
