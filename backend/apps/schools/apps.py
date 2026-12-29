from django.apps import AppConfig
from django.db.models.signals import post_delete, post_save


def _evict_school_instance_cache(sender, instance, **kwargs) -> None:
    from django.core.cache import cache

    from apps.schools.services import school_cache_key

    cache.delete(school_cache_key(str(instance.pk)))


class SchoolsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.schools"
    verbose_name = "Schools"

    def ready(self) -> None:
        from apps.schools.models import School

        post_save.connect(
            _evict_school_instance_cache,
            sender=School,
            dispatch_uid="schools_evict_school_cache_on_save",
        )
        post_delete.connect(
            _evict_school_instance_cache,
            sender=School,
            dispatch_uid="schools_evict_school_cache_on_delete",
        )
