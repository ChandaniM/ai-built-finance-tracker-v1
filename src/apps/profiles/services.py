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
