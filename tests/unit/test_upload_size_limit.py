"""Request-size bound: oversized upload POSTs get a friendly 413 before the body is read."""
# ruff: noqa: F811  (pytest fixture imported then used as argument)

import pytest
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, RequestFactory

from apps.core.middleware import UploadSizeLimitMiddleware
from tests.unit.conftest_onboarding import complete_onboarding
from tests.unit.test_onboarding import user  # noqa: F401  (fixture reused)

pytestmark = pytest.mark.django_db
LIMIT = settings.MAX_UPLOAD_BYTES + settings.UPLOAD_FORM_OVERHEAD_BYTES


def test_settings_bound_memory_use():
    assert settings.DATA_UPLOAD_MAX_MEMORY_SIZE == 1024 * 1024
    assert settings.FILE_UPLOAD_MAX_MEMORY_SIZE == 2 * 1024 * 1024
    assert LIMIT == 10 * 1024 * 1024 + 512 * 1024
    assert "apps.core.middleware.UploadSizeLimitMiddleware" in settings.MIDDLEWARE
    mw = settings.MIDDLEWARE
    assert mw.index("apps.core.middleware.UploadSizeLimitMiddleware") < mw.index(
        "django.middleware.csrf.CsrfViewMiddleware"
    )


@pytest.mark.parametrize("path", ["/imports/", "/onboarding/step-1/"])
def test_declared_oversize_is_413_and_body_never_read(path):
    called = []

    def view(request):
        called.append(1)
        raise AssertionError("must not reach the view")

    request = RequestFactory().post(path, data=b"x", content_type="multipart/form-data; boundary=b")
    request.META["CONTENT_LENGTH"] = str(LIMIT + 1)  # declared only; body is tiny
    response = UploadSizeLimitMiddleware(view)(request)
    assert response.status_code == 413 and not called
    body = response.content.decode()
    assert "too large" in body and "10 MB" in body and "Nothing was saved" in body
    assert "Traceback" not in body


@pytest.mark.parametrize("path", ["/imports/", "/onboarding/step-1/"])
def test_exactly_at_limit_passes_the_middleware(path):
    seen = []
    request = RequestFactory().post(path, data=b"x", content_type="multipart/form-data; boundary=b")
    request.META["CONTENT_LENGTH"] = str(LIMIT)
    UploadSizeLimitMiddleware(lambda r: seen.append(1) or object())(request)
    assert seen == [1]


def test_other_paths_and_gets_are_not_limited():
    seen = []
    for method, path in (("post", "/expenses/"), ("get", "/imports/")):
        request = getattr(RequestFactory(), method)(path)
        request.META["CONTENT_LENGTH"] = str(LIMIT * 5)
        UploadSizeLimitMiddleware(lambda r: seen.append(1) or object())(request)
    assert seen == [1, 1]


def test_full_stack_imports_upload_over_limit_is_413_even_with_csrf_checks(user):
    complete_onboarding(user)
    c = Client(enforce_csrf_checks=True)
    c.force_login(user)
    big = SimpleUploadedFile("big.csv", b"a" * (LIMIT + 10), content_type="text/csv")
    r = c.post("/imports/", {"statement": big})
    assert r.status_code == 413
    assert "too large" in r.content.decode()


def test_full_stack_normal_upload_still_reaches_the_view(user):
    complete_onboarding(user)
    client = Client()
    client.force_login(user)
    ok = SimpleUploadedFile("x.exe", b"MZ" + b"0" * 100)
    r = client.post("/imports/", {"statement": ok})
    assert r.status_code == 400  # refused by check_upload, not by the size bound
