from django.urls import re_path
from app.consumers import TransactionConsumer, AlertConsumer

websocket_urlpatterns = [
    re_path(r'ws/transactions/(?P<user_id>\d+)/$', TransactionConsumer.as_asgi()),
    re_path(r'ws/alerts/(?P<user_id>\d+)/$', AlertConsumer.as_asgi()),
]
