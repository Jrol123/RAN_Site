from django.db.models import Manager, Q

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from django.contrib.auth import get_user_model
    from django.db.models import QuerySet, Model

    User = get_user_model()


GLOBAL_SPECIAL_GROUPS = ["Секретарь института"]


class RLSManagerQuerySets(Manager):
    """
    Менеджер для Row-Level Security
    """

    SPECIAL_GROUPS = GLOBAL_SPECIAL_GROUPS + []

    @classmethod
    def apply_queryset(cls, queryset: "QuerySet", user: "User", model: "Model") -> "QuerySet":  # type: ignore
        """
        Применение RLS политики к queryset в зависимости от пользователя
        """
        if user.is_superuser:  # type: ignore
            return queryset

        user_groups = list(user.groups.values_list("name", flat=True))  # type: ignore

        app_label = model._meta.app_label
        model_name = model._meta.model_name

        # Получаем соответствующую политику
        policy_name = f"policy_{app_label}_{model_name}"
        policy_method = getattr(cls, policy_name, None)
        if policy_method:
            return policy_method(queryset, user, user_groups)

        return cls.default_policy_queryset(queryset, user, user_groups)

    @classmethod
    def default_policy_queryset(cls, queryset: "QuerySet", user: "User", user_groups):  # type: ignore
        """
        Политика по-умолчанию

        Обычный пользователь видит только те записи, где он является одним из авторов
        """
        if any(special_group in user_groups for special_group in cls.SPECIAL_GROUPS):
            return queryset
        if "Руководитель отдела" in user_groups:
            return queryset.filter(
                Q(author__department_at_moment=user.department)
                | Q(author__employee=user)
            ).distinct()

        # distinct ставится на случай, если человек указан два раза как автор (к примеру, автор и редактор монографии)
        return queryset.filter(author__employee=user).distinct()
    
    @classmethod
    def policy_reports_individualreport(cls,queryset: "QuerySet", user: "User", user_groups):
        if any(special_group in user_groups for special_group in cls.SPECIAL_GROUPS):
            return queryset
        if "Руководитель отдела" in user_groups:
            return queryset.filter(Q(department=user.department) | Q(created_by=user)).distinct()
        return queryset.filter(Q(created_by=user))
    
    @classmethod
    def policy_reports_departmentreport(cls,queryset: "QuerySet", user: "User", user_groups):
        if any(special_group in user_groups for special_group in cls.SPECIAL_GROUPS):
            return queryset
        if "Руководитель отдела" in user_groups:
            return queryset.filter(Q(department=user.department) | Q(created_by=user)).distinct()
        return queryset.filter(Q(created_by=user))
    
    @classmethod
    def policy_reports_cppsreport(cls,queryset: "QuerySet", user: "User", user_groups):
        if any(special_group in user_groups for special_group in cls.SPECIAL_GROUPS):
            return queryset
        if "Руководитель отдела" in user_groups:
            return queryset.filter(Q(department=user.department) | Q(created_by=user)).distinct()
        return queryset.filter(Q(created_by=user))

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


class RLSManagerPermissions:
    """
    Класс для проверки прав доступа на уровне строк (RLS).
    Содержит методы для проверки прав на объекты и queryset.
    """

    SPECIAL_GROUPS = GLOBAL_SPECIAL_GROUPS + ["Руководитель отдела"]

    @classmethod
    def can_edit_object(cls, user: "User", obj: "Model") -> bool:  # type: ignore
        """
        Проверяет, может ли пользователь редактировать объект.
        """
        if not obj or not obj.pk:
            return True

        if user.is_superuser:  # type: ignore
            return True

        model = obj.__class__

        user_groups = list(user.groups.values_list("name", flat=True))  # type: ignore

        # Проверяем наличие специальных групп
        if any in user_groups:
            return True

        app_label = model._meta.app_label
        model_name = model._meta.model_name

        method_name = f"can_edit_{app_label}_{model_name}"
        method = getattr(cls, method_name, None)

        if method:
            return method(user, obj, user_groups)

        return cls.default_can_edit_object(user, obj, user_groups)

    # @classmethod
    # def default_can_view_object(cls, user: "User", obj: Model, user_groups) -> bool:
    #     """Политика по умолчанию для просмотра объекта."""
    #     # Проверяем, есть ли у объекта поле created_by
    #     if hasattr(obj, "created_by") and obj.created_by:
    #         return obj.created_by == user

    #     # Проверяем, есть ли связь с авторами
    #     if hasattr(obj, "authors"):
    #         return obj.authors.filter(employee=user).exists()

    #     # Проверяем GenericRelation author
    #     if hasattr(obj, "author"):
    #         return obj.author.filter(employee=user).exists()

    #     return False

    @classmethod
    def default_can_edit_object(cls, user: "User", obj: "Model", user_groups) -> bool:
        """
        Политика по умолчанию для редактирования объекта

        Обычный пользователь может редактировать только те записи, чьим создателем он является
        """
        if any(special_group in user_groups for special_group in cls.SPECIAL_GROUPS):
            return True
        return obj.created_by == user  # type: ignore

    # Пример специфичных политик для моделей
    # @classmethod
    # def can_view_conferences_conferencepresentation(cls, user, obj, user_groups):
    #     """Политика для просмотра ConferencePresentation."""
    #     # Проверяем авторов
    #     return obj.author.filter(employee=user).exists()

    @classmethod
    def can_edit_conferences_conferencepresentation(cls, user, obj, user_groups):
        """Политика для редактирования ConferencePresentation."""
        # Пользователь может редактировать, если он автор И статус позволяет
        if not obj.author.filter(employee=user).exists():
            return False

        # Дополнительные проверки по статусу
        if hasattr(obj, "status"):
            # Нельзя редактировать, если статус "утверждено" или "опубликовано"
            if obj.status in ["approved", "published"]:
                # Только секретари могут редактировать утвержденные записи
                return "Секретарь института" in user_groups

        return True
