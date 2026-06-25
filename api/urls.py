from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("products", views.ProductViewSet, basename="product")

urlpatterns = [
    path("config/", views.ConfigView.as_view()),
    path("auth/csrf/", views.CsrfView.as_view()),
    path("auth/login/", views.LoginView.as_view()),
    path("auth/logout/", views.LogoutView.as_view()),
    path("auth/me/", views.MeView.as_view()),
    path("uploads/", views.UploadView.as_view()),
    path("conversations/", views.ConversationListView.as_view()),
    path("conversations/<str:room>/messages/", views.MessageListView.as_view()),
    path("", include(router.urls)),
]