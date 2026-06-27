import json
import logging

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer

from .models import Message, ChatRoom

logger = logging.getLogger(__name__)
from django.db import transaction
from labora_shared.notification_client import send_notification

class ChatConsumer(AsyncWebsocketConsumer):

    async def connect(self):

        self.user_id = self.scope.get("user_id")
        self.role = self.scope.get("role")

        logger.warning(
            f"CONNECT ATTEMPT -> "
            f"user_id={self.user_id}, "
            f"role={self.role}"
        )

        if not self.user_id:
            logger.warning(
                "No authenticated user_id found"
            )
            await self.close(code=4001)
            return

        try:
            self.job_id = int(
                self.scope["url_route"]["kwargs"]["job_id"]
            )

        except (KeyError, ValueError):
            logger.warning(
                "Invalid job_id"
            )
            await self.close(code=4000)
            return

        allowed = await self.is_user_allowed(
            self.user_id,
            self.job_id
        )

        logger.warning(
            f"ACCESS CHECK -> "
            f"user_id={self.user_id}, "
            f"job_id={self.job_id}, "
            f"allowed={allowed}"
        )

        if not allowed:
            logger.warning(
                f"ACCESS DENIED -> "
                f"user_id={self.user_id}, "
                f"job_id={self.job_id}"
            )
            await self.close(code=4003)
            return

        self.room_group_name = (
            f"chat_job_{self.job_id}"
        )

        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )

        await self.accept()

        logger.warning(
            f"CONNECTED -> "
            f"user_id={self.user_id}, "
            f"job_id={self.job_id}"
        )

    async def disconnect(self, close_code):

        if hasattr(self, "room_group_name"):
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )

        logger.warning(
            f"DISCONNECTED -> "
            f"user_id={self.user_id}, "
            f"code={close_code}"
        )

    async def receive(self, text_data):

        try:
            data = json.loads(text_data)

        except json.JSONDecodeError:
            await self.send_error(
                "Invalid JSON"
            )
            return

        content = data.get(
            "content",
            ""
        ).strip()

        receiver_id = data.get(
            "receiver_id"
        )

        if not content:
            await self.send_error(
                "Message content required"
            )
            return

        try:
            receiver_id = int(receiver_id)

        except (TypeError, ValueError):
            await self.send_error(
                "Valid receiver_id required"
            )
            return

        if receiver_id == self.user_id:
            await self.send_error(
                "Cannot send message to yourself"
            )
            return

        allowed = await self.is_user_allowed(
            receiver_id,
            self.job_id
        )

        if not allowed:
            await self.send_error(
                "Receiver not allowed in this chat"
            )
            return

        message = await self.save_message(
            sender_id=self.user_id,
            receiver_id=receiver_id,
            content=content
        )

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "chat_message",
                "id": message.id,
                "job_id": self.job_id,
                "sender_id": self.user_id,
                "receiver_id": receiver_id,
                "content": message.content,
                "created_at": (
                    message.created_at.isoformat()
                ),
            }
        )

    async def chat_message(self, event):

        await self.send(
            text_data=json.dumps(event)
        )

    async def send_error(self, message):

        await self.send(
            text_data=json.dumps({
                "error": message
            })
        )

    @database_sync_to_async
    def save_message(
            self,
            sender_id,
            receiver_id,
            content
    ):

        with transaction.atomic():
            message = Message.objects.create(
                sender_id=sender_id,
                receiver_id=receiver_id,
                job_id=self.job_id,
                content=content
            )

            transaction.on_commit(
                lambda: send_notification(
                    user_id=receiver_id,
                    notification_type="new_message",
                    title="New Message",
                    message="You received a new message.",
                    payload={
                        "message_id": message.id,
                        "job_id": self.job_id,
                        "sender_id": sender_id
                    }
                )
            )

            return message

    @database_sync_to_async
    def is_user_allowed(
        self,
        user_id,
        job_id
    ):

        room = ChatRoom.objects.filter(
            job_id=job_id
        ).first()

        logger.warning(
            f"ROOM CHECK -> "
            f"user_id={user_id}, "
            f"job_id={job_id}, "
            f"room_exists={room is not None}"
        )

        if room is None:
            return False

        logger.warning(
            f"ROOM DATA -> "
            f"client_id={room.client_id}, "
            f"freelancer_id={room.freelancer_id}"
        )

        return (
            room.client_id == user_id
            or room.freelancer_id == user_id
        )