
from django.db.models import Q
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics
from rest_framework.filters import SearchFilter, OrderingFilter
from drf_spectacular.utils import extend_schema, extend_schema_view

from .filters import EventFilter
from .models import Event
from .pagination import EventPagination
from .permissions import EventPermission
from .serializers import EventSerializer


@extend_schema_view(
    get=extend_schema(auth=[]),
)
class EventListCreateView(generics.ListCreateAPIView):
    serializer_class = EventSerializer
    permission_classes = [EventPermission]

    # Filtering, search, ordering and pagination.
    filter_backends = [
        DjangoFilterBackend,
        SearchFilter,
        OrderingFilter,
    ]

    filterset_class = EventFilter

    search_fields = [
        "title",
        "description",
        "venue",
        "location",
        "category__name",
    ]

    ordering_fields = [
        "start_datetime",
        "created_at",
        "title",
        "capacity",
    ]

    pagination_class = EventPagination

    def get_queryset(self):
        user = self.request.user

        # Admins can see every event.
        if user.is_authenticated and user.role == "ADMIN":
            queryset = Event.objects.all()

        # Organizers see their own events and public events.
        elif user.is_authenticated and user.role == "ORGANIZER":
            queryset = Event.objects.filter(
                Q(is_active=True, status=Event.Status.PUBLISHED)
                | Q(organizer=user)
            )

        # Anonymous users and attendees see public events only.
        else:
            queryset = Event.objects.filter(
                is_active=True,
                status=Event.Status.PUBLISHED,
            )

        return queryset.select_related("organizer", "category")

    def perform_create(self, serializer):
        serializer.save(organizer=self.request.user)


@extend_schema_view(
    get=extend_schema(auth=[]),
)
class EventDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = EventSerializer
    permission_classes = [EventPermission]

    def get_queryset(self):
        user = self.request.user

        if user.is_authenticated and user.role == "ADMIN":
            queryset = Event.objects.all()

        elif user.is_authenticated and user.role == "ORGANIZER":
            queryset = Event.objects.filter(
                Q(is_active=True, status=Event.Status.PUBLISHED)
                | Q(organizer=user)
            )

        else:
            queryset = Event.objects.filter(
                is_active=True,
                status=Event.Status.PUBLISHED,
            )

        return queryset.select_related("organizer", "category")

    def perform_destroy(self, instance):
        # Soft delete: preserve event history.
        instance.is_active = False
        instance.save(update_fields=["is_active", "updated_at"])
