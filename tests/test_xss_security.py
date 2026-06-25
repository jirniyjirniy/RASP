"""Security tests for vulnerability #1: stored XSS in the support chat.

The fix is applied at the output boundary (the React admin inbox renders the
message body as escaped text — see frontend/src/admin/ChatInbox.test.jsx). The
backend deliberately stores/returns the body verbatim; these tests document that
data flow (client -> WebSocket -> DB -> admin API) and confirm encoding is the
frontend's responsibility, where the fix lives.
"""
import pytest
from channels.db import database_sync_to_async
from channels.routing import URLRouter
from channels.testing import WebsocketCommunicator
from django.test import override_settings
from rest_framework.test import APIClient

import chat.routing
from chat.models import ChatRoom, Message

XSS = "<img src=x onerror=\"document.title='pwned'\">"


@pytest.mark.django_db
@pytest.mark.parametrize("vulnerable", [True, False])
def test_admin_api_returns_body_verbatim(vulnerable):
    """The backend never sanitises the body — it is returned exactly as stored,
    in both modes. (Whether it executes is the frontend's responsibility.)"""
    room = ChatRoom.objects.create(name="r1")
    Message.objects.create(room=room, sender=Message.CUSTOMER, body=XSS)
    with override_settings(VULNERABLE=vulnerable):
        data = APIClient().get("/api/conversations/r1/messages/").json()
    assert data[0]["body"] == XSS


def test_config_endpoint_exposes_mode():
    with override_settings(VULNERABLE=True):
        assert APIClient().get("/api/config/").json() == {"vulnerable": True}
    with override_settings(VULNERABLE=False):
        assert APIClient().get("/api/config/").json() == {"vulnerable": False}


@pytest.mark.django_db(transaction=True)
async def test_websocket_stores_payload_unsanitised():
    """client -> WebSocket -> DB: the payload is persisted exactly as sent."""
    app = URLRouter(chat.routing.websocket_urlpatterns)
    comm = WebsocketCommunicator(app, "/ws/chat/wsroom/")
    connected, _ = await comm.connect()
    assert connected
    await comm.send_json_to({"sender": "customer", "display_name": "eve", "body": XSS})
    echo = await comm.receive_json_from()
    assert echo["body"] == XSS
    await comm.disconnect()

    stored = await database_sync_to_async(
        lambda: Message.objects.filter(room__name="wsroom").first().body
    )()
    assert stored == XSS