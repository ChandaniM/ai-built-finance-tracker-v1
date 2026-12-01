"""Shared helpers for the privacy tests (imported, not auto-collected)."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.documents.services import store_slip
from apps.imports.models import ImportBatch
from apps.ledger.models import Category, Transaction
from apps.profiles.models import Profile, record_consent
from tests.unit.conftest_onboarding import pdf_bytes

User = get_user_model()
PW = "correct horse battery staple"


def seed_user(email: str = "seed@example.com", *, with_staged_file: bool = True):
    """A user with consent, profile, category, expenses, a slip file, and a staged import file."""
    user = User.objects.create_user(email, PW)
    record_consent(user)
    Profile.objects.create(
        user=user,
        name="Seed User",
        age=30,
        monthly_take_home=Decimal("85000"),
        annual_ctc=Decimal("1320000"),
        onboarding_step=Profile.STEP2_DONE,
    )
    cat = Category.objects.create(user=user, name="Food", is_default=True)
    for i in range(3):
        Transaction.objects.create(
            user=user, category=cat, txn_date="2026-11-0%d" % (i + 1), amount=Decimal("100")
        )
    store_slip(user, SimpleUploadedFile("s.pdf", pdf_bytes()), "application/pdf")
    if with_staged_file:
        from apps.imports.services import file_path

        key = f"staged-{user.pk}.csv"
        path = file_path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"date,amount\n2026-11-01,5\n")
        ImportBatch.objects.create(
            user=user, kind="bank", source_format="csv", file_sha256="0" * 64, storage_key=key
        )
    return user


def media_files(root) -> list:
    return [p for p in root.rglob("*") if p.is_file()]
