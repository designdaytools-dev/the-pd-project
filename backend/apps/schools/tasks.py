from celery import shared_task

from apps.schools.billing_services import run_daily_billing_automation


@shared_task(name="apps.schools.tasks.run_daily_billing_automation_task")
def run_daily_billing_automation_task() -> dict[str, int]:
    return run_daily_billing_automation()
