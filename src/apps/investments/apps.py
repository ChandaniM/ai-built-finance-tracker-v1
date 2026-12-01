from django.apps import AppConfig


class InvestmentsConfig(AppConfig):
    name = "apps.investments"

    def ready(self) -> None:
        from apps.privacy.deletion import register

        register("investments.Holding")  # delete-all must count and remove holdings (FR-18)
