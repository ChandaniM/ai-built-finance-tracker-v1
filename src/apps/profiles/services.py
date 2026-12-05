"""Step 1 validation and save (T-022, T-024, T-026). Views stay thin.

Order matters for FR-23: age is read FIRST; if it is under 18 nothing else is looked at, no file
is inspected or stored, and no row is created.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

from django.db import IntegrityError, transaction

from apps.documents.services import UploadError, check_slip, store_slip

from .models import Profile
from .validators import (
    clean_employer,
    clean_name,
    ctc_below_twelve_months,
    is_under_18,
    parse_age,
    parse_inr,
)


@dataclass
class Step1Result:
    under_18: bool = False
    errors: dict[str, str] = field(default_factory=dict)
    ctc_warning: bool = False
    salary: Decimal | None = None
    ctc: Decimal | None = None
    saved: Profile | None = None
    already_saved: bool = False


@dataclass
class EditResult:
    under_18: bool = False
    errors: dict[str, str] = field(default_factory=dict)
    ctc_warning: bool = False
    salary: Decimal | None = None
    ctc: Decimal | None = None
    saved: bool = False
    slip_replaced: bool = False


def edit_profile(user, profile: Profile, data, files, request=None) -> EditResult:
    """Guarded edit of name, age, salary, CTC and optionally the slip. Same validators as step 1.

    Under 18: refused first, nothing saved, no file inspected. Any error: nothing saved.
    The audit event carries no amounts, names or file names.
    """
    from django.db import transaction

    from apps.documents.models import Document
    from apps.documents.services import remove_stored_file
    from apps.privacy import audit
    from apps.privacy.models import AuditEvent

    result = EditResult()
    if is_under_18(data.get("age")):
        result.under_18 = True
        return result

    name, err = clean_name(data.get("name"))
    if err:
        result.errors["name"] = err
    age, err = parse_age(data.get("age"))
    if err:
        result.errors["age"] = err
    salary, err = parse_inr(data.get("salary"), "monthly salary")
    if err:
        result.errors["salary"] = err
    ctc, err = parse_inr(data.get("ctc"), "annual CTC")
    if err:
        result.errors["ctc"] = err
    employer, err = clean_employer(data.get("employer_name"))
    if err:
        result.errors["employer_name"] = err
    result.salary, result.ctc = salary, ctc
    result.ctc_warning = ctc_below_twelve_months(salary, ctc)

    upload = files.get("slip")
    mime = None
    if upload is not None:
        try:
            mime = check_slip(upload)
        except UploadError as exc:
            result.errors["slip"] = f"{exc} Choose the file again."
    if result.errors:
        return result

    old_docs: list[Document] = []
    changed = [
        label
        for label, old, new in (
            ("name", profile.name, name),
            ("age", profile.age, age),
            ("salary", profile.monthly_take_home, salary),
            ("ctc", profile.annual_ctc, ctc),
            ("employer", profile.employer_name, employer),
        )
        if old != new
    ]
    with transaction.atomic():
        profile.name, profile.age = name, age
        profile.monthly_take_home, profile.annual_ctc = salary, ctc
        profile.employer_name = employer
        profile.save(
            update_fields=["name", "age", "monthly_take_home", "annual_ctc", "employer_name"]
        )
        if "salary" in changed or "employer" in changed:
            from apps.salary.services import sync_matches  # T-119: re-check the credits

            sync_matches(user)
        if upload is not None:
            old_docs = list(
                Document.objects.for_user(user).filter(
                    kind=Document.SALARY_SLIP, deleted_at__isnull=True
                )
            )
            store_slip(user, upload, mime)
            for d in old_docs:
                d.delete()  # instance keeps storage_key for the file removal below
            result.slip_replaced = True
            changed.append("slip")
        # Field NAMES only, never values. No audit schema change: carried in object_type.
        audit.record(
            AuditEvent.PROFILE_EDIT,
            user=user,
            object_type="Profile:" + ",".join(changed) if changed else "Profile",
            object_id=profile.pk,
            request=request,
        )
    for doc in old_docs:  # files go only after the transaction committed
        remove_stored_file(doc)
    result.saved = True
    return result


def submit_step1(user, data, files) -> Step1Result:
    result = Step1Result()
    if is_under_18(data.get("age")):
        result.under_18 = True  # FR-23: stop here. No profile, no file, no draft.
        return result

    name, err = clean_name(data.get("name"))
    if err:
        result.errors["name"] = err
    age, err = parse_age(data.get("age"))
    if err:
        result.errors["age"] = err
    salary, err = parse_inr(data.get("salary"), "monthly salary")
    if err:
        result.errors["salary"] = err
    ctc, err = parse_inr(data.get("ctc"), "annual CTC")
    if err:
        result.errors["ctc"] = err
    employer, err = clean_employer(data.get("employer_name"))
    if err:
        result.errors["employer_name"] = err
    result.salary, result.ctc = salary, ctc
    result.ctc_warning = ctc_below_twelve_months(salary, ctc)

    upload = files.get("slip")
    mime = None
    if upload is None:
        result.errors["slip"] = "Add your salary slip (PDF, JPG or PNG)."
    else:
        try:
            mime = check_slip(upload)
        except UploadError as exc:
            # A file WAS sent and refused. Browsers cannot re-fill a file input, so say so (S2-5).
            result.errors["slip"] = f"{exc} Choose the file again."
    if result.errors:
        return result

    try:
        with transaction.atomic():
            profile = Profile.objects.create(
                user=user,
                name=name,
                age=age,
                monthly_take_home=salary,
                annual_ctc=ctc,
                employer_name=employer,
                onboarding_step=Profile.STEP1_SAVED,
            )
            # Profile row is created first: a duplicate raises before any file is written.
            # store_slip removes its own file if its row insert fails.
            store_slip(user, upload, mime)
    except IntegrityError:
        result.already_saved = True  # double submit: profile exists (one per user)
        return result
    result.saved = profile
    return result
