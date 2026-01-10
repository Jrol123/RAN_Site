from django.db.models import Manager

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from django.contrib.auth import get_user_model
    from django.db.models import QuerySet, Model

    User = get_user_model()


class RLSManager(Manager):
    """
    Менеджер для Row-Level Security
    """

    @classmethod
    def apply_queryset(cls, queryset: "QuerySet", user: "User", model: "Model") -> "QuerySet":  # type: ignore
        """
        Применение RLS политики к queryset в зависимости от пользователя
        """
        user_groups = list(user.groups.values_list("name", flat=True))  # type: ignore

        if user.is_superuser:  # type: ignore
            return queryset

        # Для разных моделей разные политики
        model_name = model._meta.model_name
        app_label = model._meta.app_label

        # Получаем соответствующую политику
        policy_method = getattr(cls, f"policy_{app_label}_{model_name}", None)
        if policy_method:
            return policy_method(queryset, user, user_groups)

        return cls.default_policy_queryset(queryset, user, user_groups)

    @classmethod
    def default_policy_queryset(cls, queryset: "QuerySet", user: "User", user_groups):  # type: ignore
        """
        Политика по-умолчанию

        Пользователь видит только те записи, где он является одним из авторов
        """
        # distinct ставится на случай, если человек указан два раза как автор (к примеру, автор и редактор монографии)
        return queryset.filter(author__employee=user).distinct()

    # Политики для конкретных моделей

    # def policy_conferences_presentations_conferencepresentation(
    #     self, queryset, user, user_groups
    # ):
    #     """Политика для ConferencePresentation"""

    #     # Руководители грантов видят всё
    #     if "Руководители грантов" in user_groups:
    #         return queryset.all()

    #     # Руководители департаментов видят записи своего департамента
    #     if "Руководители департаментов" in user_groups:
    #         try:
    #             User = get_user_model()

    #             employee = User.objects.get(user=user)
    #             if employee.department:
    #                 # Получаем авторов из того же департамента
    #                 department_authors = User.objects.filter(
    #                     employee__department=employee.department
    #                 )
    #                 return queryset.filter(
    #                     Q(author__in=department_authors)
    #                     | Q(author__employee__department=employee.department)
    #                 ).distinct()
    #         except Exception:
    #             pass

    #     # Ученые видят только свои записи или где они авторы
    #     if "Ученые" in user_groups:
    #         return queryset.filter(Q(author__employee__user=user)).distinct()

    #     # # По умолчанию - только свои записи
    #     # return queryset.filter(created_by=user)

    # def policy_publications_publication(self, queryset, user, user_groups):
    #     """Политика для Publication"""
    #     # Аналогично ConferencePresentation
    #     if "Руководители грантов" in user_groups:
    #         return queryset.all()

    #     if "Руководители департаментов" in user_groups:
    #         try:
    #             User = get_user_model()

    #             employee = User.objects.get(user=user)
    #             if employee.department:
    #                 department_authors = User.objects.filter(
    #                     employee__department=employee.department
    #                 )
    #                 return queryset.filter(
    #                     Q(created_by__in=department_authors)
    #                     | Q(authors__employee__department=employee.department)
    #                 ).distinct()
    #         except Exception:
    #             pass

    #     if "Ученые" in user_groups:
    #         return queryset.filter(
    #             Q(authors__employee__user=user)
    #         ).distinct()

    #     return queryset.filter(created_by=user)
