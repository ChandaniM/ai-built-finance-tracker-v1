"""Shared helpers for the onboarding tests (imported, not auto-collected)."""

import base64

from django.core.files.uploadedfile import SimpleUploadedFile

PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
)
JPEG_MIN = (
    b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
    b"\xff\xdb\x00\x43\x00" + b"\x08" * 64 + b"\xff\xd9"
)


def pdf_bytes(size: int = 2048) -> bytes:
    body = b"%PDF-1.4\n1 0 obj<</Type/Catalog>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n"
    return body + b"\n" * max(0, size - len(body))


def upload(name: str, content: bytes, content_type: str = "application/octet-stream"):
    return SimpleUploadedFile(name, content, content_type=content_type)


def complete_onboarding(user):
    """Give a user a finished profile so "/" shows the page instead of redirecting to step 1."""
    from decimal import Decimal

    from apps.profiles.models import Profile

    return Profile.objects.create(
        user=user,
        name="Test User",
        age=30,
        monthly_take_home=Decimal("85000"),
        annual_ctc=Decimal("1320000"),
        onboarding_step=Profile.STEP2_DONE,
    )


VALID = {"name": "Asha Rao", "age": "28", "salary": "85,000", "ctc": "13,20,000"}
