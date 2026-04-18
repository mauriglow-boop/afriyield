"""
Real-time event publisher for WebSocket clients
"""
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer


def publish_transaction_update(transaction):
    layer = get_channel_layer()
    if not layer:
        return

    payload = {
        'event': 'transaction_updated',
        'id': str(transaction.id),
        'transaction_id': str(transaction.transaction_id),
        'user_id': transaction.user_id,
        'type': transaction.transaction_type,
        'status': transaction.status,
        'amount': float(transaction.amount),
        'asset': transaction.asset,
        'payment_method': transaction.payment_method,
        'updated_at': transaction.updated_at.isoformat(),
    }

    group_name = f'realtime_transactions_{transaction.user_id}'
    async_to_sync(layer.group_send)(
        group_name,
        {
            'type': 'transaction_update',
            'data': payload,
        }
    )


def publish_alert_created(alert):
    layer = get_channel_layer()
    if not layer:
        return

    payload = {
        'event': 'alert_created',
        'id': alert.id,
        'user_id': alert.user_id,
        'type': alert.alert_type,
        'severity': alert.severity,
        'title': alert.title,
        'message': alert.message,
        'created_at': alert.created_at.isoformat(),
    }

    group_name = f'realtime_alerts_{alert.user_id}'
    async_to_sync(layer.group_send)(
        group_name,
        {
            'type': 'alert_update',
            'data': payload,
        }
    )
