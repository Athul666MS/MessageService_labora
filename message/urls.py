from django.urls import path
from message.views import CreateChatRoomView,chat_history

urlpatterns = [
    path(
        "internal/chatrooms/create/",
        CreateChatRoomView.as_view(),
        name="create-chat-room"
    ),
    path(
        "chat/history/",
        chat_history,
        name="chat-history"
    ),
]