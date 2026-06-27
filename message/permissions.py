from rest_framework.permissions import BasePermission


class HasRole(BasePermission):
    allowed_roles = []

    def has_permission(self, request, view):
        user_role = getattr(request.user, "role", None)
        if user_role is None:
            return False
        return (
            request.user
            and request.user.is_authenticated
            and str(user_role).strip().lower() in self.allowed_roles
        )


class IsClientOrFreelancer(HasRole):
    allowed_roles = ["client", "freelancer"]

class IsAdmin(HasRole):
    allowed_roles = ["labora_admin"]
