
import django_filters

from .models import Event


class EventFilter(django_filters.FilterSet):
    location = django_filters.CharFilter(
        field_name="location",
        lookup_expr="icontains",
    )

    category = django_filters.NumberFilter(
        field_name="category_id",
    )

    start_date = django_filters.DateFilter(
        field_name="start_datetime",
        lookup_expr="date__gte",
    )

    end_date = django_filters.DateFilter(
        field_name="start_datetime",
        lookup_expr="date__lte",
    )

    class Meta:
        model = Event
        fields = [
            "location",
            "category",
            "start_date",
            "end_date",
        ]
