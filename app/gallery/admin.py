from django.contrib import admin
from django.contrib.auth.admin import GroupAdmin, UserAdmin
from django.contrib.auth.models import Group, User
from django.utils.html import format_html
from .models import Work,Article,Message,Letter

admin.site.site_header = "LUMIÈRE"
admin.site.index_title = "Управление музеем"

class MuseumLabels:
    change_list_template = "admin/museum_change_list.html"
    object_cases = ("запись", "записи")

    def changelist_view(self, request, extra_context=None):
        accusative, _ = self.object_cases
        action = "изменения" if self.has_change_permission(request) else "просмотра"
        title = f"Выберите {accusative}" if "_popup" in request.GET else f"Выберите {accusative} для {action}"
        context = {"museum_add_label": f"Добавить {accusative}", "title": title}
        return super().changelist_view(request, {**context, **(extra_context or {})})

    def render_change_form(self, request, context, add=False, change=False, form_url="", obj=None):
        accusative, genitive = self.object_cases
        if add:
            context["title"] = f"Добавить {accusative}"
        elif self.has_change_permission(request, obj):
            context["title"] = f"Изменить {accusative}"
        else:
            context["title"] = f"Просмотр {genitive}"
        return super().render_change_form(request, context, add, change, form_url, obj)


class SuperuserOnly:
    def has_module_permission(self, request):
        return request.user.is_superuser and super().has_module_permission(request)

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser and super().has_view_permission(request, obj)

    def has_add_permission(self, request):
        return request.user.is_superuser and super().has_add_permission(request)

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser and super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser and super().has_delete_permission(request, obj)


admin.site.unregister(User)
admin.site.unregister(Group)


@admin.register(User)
class MuseumUserAdmin(MuseumLabels, SuperuserOnly, UserAdmin):
    object_cases = ("пользователя", "пользователя")

    def has_delete_permission(self, request, obj=None):
        return (obj is None or obj.pk != request.user.pk) and super().has_delete_permission(request, obj)


@admin.register(Group)
class MuseumGroupAdmin(MuseumLabels, SuperuserOnly, GroupAdmin):
    object_cases = ("группу", "группы")


class Documents(MuseumLabels, admin.ModelAdmin):
    readonly_fields = ["attachment"]
    @admin.display(description="Документ")
    def attachment(self,obj):
        if obj and obj.file:
            return format_html('<a href="/document/{}/{}/">Скачать документ</a>',obj._meta.model_name,obj.pk)

@admin.register(Work)
class Collection(Documents):
    object_cases = ("картину", "картины")
    list_display = ["title","artist","year","style","published"]
    list_filter = ["era","style","artist","published"]
    search_fields = ["title","artist"]
    list_editable = ["published"]

@admin.register(Letter)
class Letters(Documents):
    object_cases = ("обращение", "обращения")
    exclude = ["file"]
    list_display = ["email","date","answered","attachment"]
    list_filter = ["answered"]
    list_editable = ["answered"]

@admin.register(Message)
class Chat(MuseumLabels, admin.ModelAdmin):
    object_cases = ("сообщение", "сообщения")
    list_display = ["visitor","date","guide","body"]
    list_filter = ["guide","visitor"]

@admin.register(Article)
class Journal(MuseumLabels, admin.ModelAdmin):
    object_cases = ("статью", "статьи")
    list_display = ["title","work","published"]
    list_editable = ["published"]

