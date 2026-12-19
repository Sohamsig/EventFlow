
from rest_framework.permissions import SAFE_METHODS, BasePermission


class EventPermission(BasePermission):
    """
    Public users can read published, active events.
    Organizers can create and manage their own events.
    Admins can manage every event.
    """

    message = "You do not have permission to perform this action."

    def has_permission(self, request, view):
        # Browsing events is allowed without authentication.
        if request.method in SAFE_METHODS:
            return True

        user = request.user

        return (
            user
            and user.is_authenticated
            and user.role in ("ORGANIZER", "ADMIN")
        )

    def has_object_permission(self, request, view, obj):
        user = request.user

        # Admins can access every event.
        if user and user.is_authenticated and user.role == "ADMIN":
            return True

        # Organizers can access their own events.
        is_owner = (
            user
            and user.is_authenticated
            and obj.organizer_id == user.id
        )

        if is_owner:
            return True

        # Everyone else can only read published, active events.
        if request.method in SAFE_METHODS:
            return (
                obj.is_active
                and obj.status == obj.Status.PUBLISHED
            )

        return False
