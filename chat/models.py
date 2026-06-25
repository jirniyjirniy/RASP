from django.db import models


class ChatRoom(models.Model):
    """A support conversation. `name` is a simple room identifier used in the
    WebSocket URL (e.g. ws://host/ws/chat/<name>/)."""

    name = models.CharField(max_length=100, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Message(models.Model):
    """A single chat message.

    Data-flow for the stored-XSS vulnerability:
        customer browser -> WebSocket -> consumer -> Message.body (DB)
        -> support-agent dashboard renders body -> agent browser executes it.

    `body` is stored verbatim on purpose; the vulnerability lives in how the
    agent template renders it (see Step 3 / Step 6).
    """

    CUSTOMER = "customer"
    AGENT = "agent"
    SENDER_CHOICES = [
        (CUSTOMER, "Customer"),
        (AGENT, "Agent"),
    ]

    room = models.ForeignKey(
        ChatRoom, related_name="messages", on_delete=models.CASCADE
    )
    sender = models.CharField(
        max_length=20, choices=SENDER_CHOICES, default=CUSTOMER
    )
    display_name = models.CharField(max_length=100, blank=True)
    body = models.TextField(blank=True)
    # Optional image/file attachment sent from the chat widget. Stored as a URL
    # produced by the (vulnerable) upload endpoint.
    attachment_url = models.CharField(max_length=500, blank=True)
    attachment_name = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"[{self.room}] {self.sender}: {self.body[:40]}"