from django.apps import AppConfig


class SalaryConfig(AppConfig):
    name = "apps.salary"

    def ready(self) -> None:
        from apps.privacy.deletion import register

        register("salary.SalaryMatch")  # delete-all must count and remove matches (FR-18)
