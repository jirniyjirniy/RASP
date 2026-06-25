from django.db import models


class Upload(models.Model):
    """A user-uploaded file.

    Vulnerability (Step 4): in VULNERABLE mode the upload view accepts any
    file type/extension and stores it under MEDIA_ROOT, where it is served
    back to browsers — enabling, e.g., upload of an .html/.svg payload that
    runs JavaScript, or a server-side script. The fix (Step 6) validates the
    extension/content-type allow-list and neutralises the stored file.
    """

    file = models.FileField(upload_to="uploads/")
    original_name = models.CharField(max_length=255)
    content_type = models.CharField(max_length=100, blank=True)
    size = models.PositiveIntegerField(default=0)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at"]

    def __str__(self):
        return self.original_name