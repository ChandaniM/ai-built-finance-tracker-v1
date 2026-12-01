from django.apps import AppConfig


class PrivacyConfig(AppConfig):
    name = "apps.privacy"

    def ready(self) -> None:
        from . import signals  # noqa: F401  (connects the consent and login audit receivers)
        from .deletion import register_core

        register_core()
