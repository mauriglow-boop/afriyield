import json
from channels.generic.websocket import AsyncJsonWebsocketConsumer


class TransactionConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        user = self.scope.get('user')
        params = self.scope.get('url_route', {}).get('kwargs', {})
        user_id = params.get('user_id')

        if user is None or user.is_anonymous or str(user.id) != str(user_id):
            await self.close(code=4001)
            return

        self.group_name = f'realtime_transactions_{user_id}'
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def transaction_update(self, event):
        await self.send_json(event['data'])


class AlertConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        user = self.scope.get('user')
        params = self.scope.get('url_route', {}).get('kwargs', {})
        user_id = params.get('user_id')

        if user is None or user.is_anonymous or str(user.id) != str(user_id):
            await self.close(code=4001)
            return

        self.group_name = f'realtime_alerts_{user_id}'
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def alert_update(self, event):
        await self.send_json(event['data'])
