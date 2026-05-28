from django.conf import settings
from django.db.models import Q

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Message, ChatRoom
from .serializers import MessageSerializer
from .permissions import IsAdmin, IsClientOrFreelancer
import traceback

@api_view(["GET"])
@permission_classes([
    IsAuthenticated,
    (IsClientOrFreelancer | IsAdmin)
])
def chat_history(request):

    job_id = request.query_params.get("job_id")
    user_id = request.user.id

    if not job_id:
        return Response(
            {"error": "job_id is required"},
            status=status.HTTP_400_BAD_REQUEST
        )

    messages = Message.objects.filter(
        Q(sender_id=user_id) |
        Q(receiver_id=user_id),
        job_id=job_id
    ).order_by("created_at")

    serializer = MessageSerializer(
        messages,
        many=True
    )

    return Response(
        serializer.data,
        status=status.HTTP_200_OK
    )


class CreateChatRoomView(APIView):

    authentication_classes = []
    permission_classes = []

    def post(self, request):

        service_key = request.headers.get(
            "X-Service-Key"
        )

        if (
            service_key
            != settings.SERVICE_API_KEY
        ):
            return Response(
                {
                    "error":
                    "Unauthorized"
                },
                status=status.HTTP_401_UNAUTHORIZED
            )

        job_id = request.data.get(
            "job_id"
        )

        client_id = request.data.get(
            "client_id"
        )

        freelancer_id = request.data.get(
            "freelancer_id"
        )

        if not all([
            job_id,
            client_id,
            freelancer_id
        ]):
            return Response(
                {
                    "error":
                    (
                        "job_id, client_id "
                        "and freelancer_id "
                        "are required"
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        try:

            room, created = (
                ChatRoom.objects
                .get_or_create(
                    job_id=job_id,
                    defaults={
                        "client_id":
                            client_id,

                        "freelancer_id":
                            freelancer_id,
                    }
                )
            )

            return Response(
                {
                    "room_id":
                        room.id,

                    "job_id":
                        room.job_id,

                    "client_id":
                        room.client_id,

                    "freelancer_id":
                        room.freelancer_id,

                    "created":
                        created,
                },
                status=
                status.HTTP_201_CREATED
                if created
                else status.HTTP_200_OK
            )
        except Exception as e:
            traceback.print_exc()

            return Response(
                {
                    "error": str(e)
                },
                status=500
            )