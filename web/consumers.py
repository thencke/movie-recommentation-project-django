from channels.generic.websocket import AsyncJsonWebsocketConsumer

from web.training_state import get_state_snapshot


class TrainingProgressConsumer(AsyncJsonWebsocketConsumer):
    group_name = "training_progress"

    async def connect(self):
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()
        await self.send_json({
            "type": "snapshot",
            "state": get_state_snapshot(),
        })

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def training_message(self, event):
        await self.send_json(event["payload"])
