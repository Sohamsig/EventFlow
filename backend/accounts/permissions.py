from rest_framework.permissions import BasePermission


class IsAdminRole(BasePermission):
    """
    Allow access only to authenticated users with the ADMIN role.
    """

    message = "You must have an admin role to perform this action."

    def has_permission(self, request, view):
        user = request.user

        return (
            user
            and user.is_authenticated
            and user.role == "ADMIN"
        )


class IsOrganizerOrAdmin(BasePermission):
    """
    Allow access to authenticated organizers and administrators.
    """

    message = "You must be an organizer or admin to perform this action."

    def has_permission(self, request, view):
        user = request.user

        return (
            user
            and user.is_authenticated
            and user.role in ("ORGANIZER", "ADMIN")
        )
