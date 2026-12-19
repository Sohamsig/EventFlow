
from django.contrib import admin

from .models import Category, Event


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("name",)
    ordering = ("name",)


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "organizer",
        "category",
        "start_datetime",
        "capacity",
        "status",
        "is_active",
    )
    list_filter = ("status", "is_active", "category")
    search_fields = ("title", "location", "venue", "organizer__email")
    readonly_fields = ("created_at", "updated_at")
    ordering = ("-created_at",)
