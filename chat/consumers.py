import json

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer

from .models import ChatRoom, Message


class ChatConsumer(AsyncWebsocketConsumer):
    """Support-chat consumer.

    Customers and the support agent join the same per-room group. Each incoming
    message is persisted to the DB and broadcast to everyone in the room.

    Note: the message body is stored verbatim on purpose. The stored-XSS
    vulnerability is in how the *agent dashboard* renders that body (see
    templates/chat/agent.html); the fix is output-encoding there, not here.
    """

    async def connect(self):
        self.room_name = self.scope["url_route"]["kwargs"]["room_name"]
        self.group_name = f"chat_{self.room_name}"
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, code):
        await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive(self, text_data=None, bytes_data=None):
        try:
            data = json.loads(text_data or "{}")
        except json.JSONDecodeError:
            return

        sender = data.get("sender", Message.CUSTOMER)
        if sender not in (Message.CUSTOMER, Message.AGENT):
            sender = Message.CUSTOMER
        display_name = (data.get("display_name") or "").strip()[:100]
        body = data.get("body") or ""
        attachment_url = (data.get("attachment_url") or "").strip()[:500]
        attachment_name = (data.get("attachment_name") or "").strip()[:255]
        if not body.strip() and not attachment_url:
            return

        await self.save_message(
            self.room_name, sender, display_name, body, attachment_url, attachment_name
        )
        await self.channel_layer.group_send(
            self.group_name,
            {
                "type": "chat.message",
                "sender": sender,
                "display_name": display_name,
                "body": body,
                "attachment_url": attachment_url,
                "attachment_name": attachment_name,
            },
        )

    async def chat_message(self, event):
        await self.send(
            text_data=json.dumps(
                {
                    "sender": event["sender"],
                    "display_name": event["display_name"],
                    "body": event["body"],
                    "attachment_url": event.get("attachment_url", ""),
                    "attachment_name": event.get("attachment_name", ""),
                }
            )
        )

    @database_sync_to_async
    def save_message(
        self, room_name, sender, display_name, body, attachment_url, attachment_name
    ):
        room, _ = ChatRoom.objects.get_or_create(name=room_name)
        Message.objects.create(
            room=room,
            sender=sender,
            display_name=display_name,
            body=body,
            attachment_url=attachment_url,
            attachment_name=attachment_name,
        )