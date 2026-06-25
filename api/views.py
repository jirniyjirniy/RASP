from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.views.decorators.csrf import ensure_csrf_cookie
from django.utils.decorators import method_decorator
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from chat.models import ChatRoom, Message
from shop.models import Product
from uploads.services import save_upload

from .serializers import (
    ConversationSerializer,
    MessageSerializer,
    ProductSerializer,
)


class ConfigView(APIView):
    """Expose the lab mode so the frontend can mirror the vulnerability."""

    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"vulnerable": settings.VULNERABLE})


@method_decorator(ensure_csrf_cookie, name="get")
class CsrfView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"detail": "CSRF cookie set"})


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        user = authenticate(
            request,
            username=request.data.get("username"),
            password=request.data.get("password"),
        )
        if user is None:
            return Response(
                {"detail": "Invalid credentials"},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        login(request, user)
        return Response({"username": user.username, "is_staff": user.is_staff})


class LogoutView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        logout(request)
        return Response({"detail": "logged out"})


class MeView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        if request.user.is_authenticated:
            return Response(
                {
                    "username": request.user.username,
                    "is_staff": request.user.is_staff,
                }
            )
        return Response({"username": None, "is_staff": False})


class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [AllowAny()]
        return [IsAdminUser()]


class UploadView(APIView):
    """Chat-widget upload endpoint. VULNERABLE: accepts any file."""

    permission_classes = [AllowAny]

    def post(self, request):
        uploaded = request.FILES.get("file")
        if not uploaded:
            return Response(
                {"detail": "No file provided"}, status=status.HTTP_400_BAD_REQUEST
            )
        upload, error = save_upload(uploaded)
        if error:
            return Response({"detail": error}, status=status.HTTP_400_BAD_REQUEST)
        return Response(
            {"url": upload.file.url, "name": upload.original_name},
            status=status.HTTP_201_CREATED,
        )


class ConversationListView(APIView):
    """Admin inbox: list of chat rooms with a short preview."""

    permission_classes = [IsAdminUser]

    def get(self, request):
        data = []
        for room in ChatRoom.objects.all():
            last = room.messages.order_by("-created_at").first()
            data.append(
                {
                    "room": room.name,
                    "message_count": room.messages.count(),
                    "last_message": (last.body if last else ""),
                    "updated_at": (last.created_at if last else room.created_at),
                }
            )
        data.sort(key=lambda d: d["updated_at"], reverse=True)
        return Response(ConversationSerializer(data, many=True).data)


class MessageListView(APIView):
    """Messages for a room.

    Used both by the customer widget (renders safely) and the admin inbox
    (the XSS sink renders body via dangerouslySetInnerHTML in VULNERABLE mode).
    """

    permission_classes = [AllowAny]

    def get(self, request, room):
        messages = Message.objects.filter(room__name=room)
        return Response(MessageSerializer(messages, many=True).data)