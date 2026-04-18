"""
Celery configuration for async tasks
"""

import os
from celery import Celery

# Set the default Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

app = Celery('afri')

# Load configuration from Django settings
app.config_from_object('django.conf:settings', namespace='CELERY')

# Auto-discover tasks from all registered Django apps
app.autodiscover_tasks()

# Celery Beat schedule for periodic tasks
app.conf.beat_schedule = {
    'reconcile-pending-transactions': {
        'task': 'app.tasks.reconcile_pending_transactions',
        'schedule': 300.0,  # Run every 5 minutes
    },
    'process-settlement': {
        'task': 'app.tasks.process_settlement',
        'schedule': 86400.0,  # Run daily
    },
    'check-transaction-status': {
        'task': 'app.tasks.check_transaction_status',
        'schedule': 600.0,  # Run every 10 minutes
    },
}

@app.task(bind=True)
def debug_task(self):
    print(f'Request: {self.request!r}')
