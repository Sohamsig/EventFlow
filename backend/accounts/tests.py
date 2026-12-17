from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase

from .permissions import IsAdminRole, IsOrganizerOrAdmin

User = get_user_model()


class RegistrationTests(APITestCase):
    def setUp(self):
        self.url = reverse("register")
        self.valid_data = {
            "email": "newuser@example.com",
            "first_name": "New",
            "last_name": "User",
            "password": "Strong!Password92",
        }

    def test_user_can_register(self):
        response = self.client.post(
            self.url, self.valid_data, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["role"], User.Role.ATTENDEE)
        self.assertNotIn("password", response.data)
        self.assertTrue(
            User.objects.filter(email="newuser@example.com").exists()
        )

    def test_registration_cannot_assign_admin_role(self):
        data = {
            **self.valid_data,
            "role": User.Role.ADMIN,
        }

        response = self.client.post(self.url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["role"], User.Role.ATTENDEE)

    def test_duplicate_email_is_rejected(self):
        User.objects.create_user(
            email="newuser@example.com",
            password="Strong!Password92",
        )

        response = self.client.post(
            self.url, self.valid_data, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_weak_password_is_rejected(self):
        data = {
            **self.valid_data,
            "password": "123",
        }

        response = self.client.post(self.url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", response.data)


class AuthenticationTests(APITestCase):
    def setUp(self):
        self.password = "Strong!Password92"

        self.user = User.objects.create_user(
            email="attendee@example.com",
            password=self.password,
            first_name="Test",
            last_name="Attendee",
        )

    def test_valid_login_returns_jwt_tokens(self):
        response = self.client.post(
            reverse("login"),
            {
                "email": self.user.email,
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

    def test_invalid_password_is_rejected(self):
        response = self.client.post(
            reverse("login"),
            {
                "email": self.user.email,
                "password": "WrongPassword123!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_authenticated_user_can_view_own_profile(self):
        login_response = self.client.post(
            reverse("login"),
            {
                "email": self.user.email,
                "password": self.password,
            },
            format="json",
        )

        access_token = login_response.data["access"]

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {access_token}"
        )

        response = self.client.get(reverse("me"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["email"], self.user.email)
        self.assertEqual(response.data["role"], User.Role.ATTENDEE)
        self.assertNotIn("password", response.data)

    def test_profile_requires_authentication(self):
        response = self.client.get(reverse("me"))

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class RolePermissionTests(APITestCase):
    def test_admin_permission_allows_admin(self):
        user = User(email="admin@example.com", role=User.Role.ADMIN)
        request = SimpleNamespace(user=user)

        self.assertTrue(IsAdminRole().has_permission(request, None))

    def test_admin_permission_rejects_attendee(self):
        user = User(email="attendee@example.com", role=User.Role.ATTENDEE)
        request = SimpleNamespace(user=user)

        self.assertFalse(IsAdminRole().has_permission(request, None))

    def test_organizer_permission_allows_organizer(self):
        user = User(
            email="organizer@example.com",
            role=User.Role.ORGANIZER,
        )
        request = SimpleNamespace(user=user)

        self.assertTrue(
            IsOrganizerOrAdmin().has_permission(request, None)
        )

    def test_organizer_permission_allows_admin(self):
        user = User(email="admin@example.com", role=User.Role.ADMIN)
        request = SimpleNamespace(user=user)

        self.assertTrue(
            IsOrganizerOrAdmin().has_permission(request, None)
        )

    def test_organizer_permission_rejects_attendee(self):
        user = User(email="attendee@example.com", role=User.Role.ATTENDEE)
        request = SimpleNamespace(user=user)

        self.assertFalse(
            IsOrganizerOrAdmin().has_permission(request, None)
        )

    def test_admin_permission_rejects_anonymous_user(self):
        request = SimpleNamespace(user=AnonymousUser())

        self.assertFalse(IsAdminRole().has_permission(request, None))


    def test_superuser_must_have_admin_role(self):
        with self.assertRaises(ValueError):
            User.objects.create_superuser(
                email="invalid.admin@example.com",
                password="Strong!Password92",
                role=User.Role.ATTENDEE,
            )
