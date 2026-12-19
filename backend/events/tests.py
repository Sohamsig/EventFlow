
from datetime import datetime, time, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Category, Event
from .serializers import EventSerializer

User = get_user_model()


class EventSerializerTests(TestCase):

    def setUp(self):
        self.organizer = User.objects.create_user(
            email="organizer@example.com",
            password="Strong!Password92",
            role=User.Role.ORGANIZER,
        )

        self.category = Category.objects.create(
            name="Technology",
            description="Technology events",
        )

        self.start = timezone.now() + timedelta(days=7)
        self.end = self.start + timedelta(hours=2)

        self.valid_data = {
            "title": "Developer Conference",
            "description": "A technology conference",
            "category": self.category.id,
            "venue": "Convention Center",
            "location": "Aurangabad",
            "start_datetime": self.start,
            "end_datetime": self.end,
            "capacity": 200,
        }


    def test_new_event_cannot_be_created_as_published(self):
        data = {
            **self.valid_data,
            "status": Event.Status.PUBLISHED,
        }

        serializer = EventSerializer(data=data)

        self.assertFalse(serializer.is_valid())
        self.assertIn("status", serializer.errors)

    def test_draft_event_can_be_published(self):
        event = Event.objects.create(
            **{
                key: value
                for key, value in self.valid_data.items()
                if key != "category"
            },
            organizer=self.organizer,
            category=self.category,
        )

        serializer = EventSerializer(
            instance=event,
            data={"status": Event.Status.PUBLISHED},
            partial=True,
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)

        updated_event = serializer.save()

        self.assertEqual(
            updated_event.status,
            Event.Status.PUBLISHED,
        )

    def test_published_event_can_be_completed(self):
        event = Event.objects.create(
            **{
                key: value
                for key, value in self.valid_data.items()
                if key != "category"
            },
            organizer=self.organizer,
            category=self.category,
            status=Event.Status.PUBLISHED,
        )

        serializer = EventSerializer(
            instance=event,
            data={"status": Event.Status.COMPLETED},
            partial=True,
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()

        event.refresh_from_db()

        self.assertEqual(event.status, Event.Status.COMPLETED)

    def test_completed_event_cannot_be_published_again(self):
        event = Event.objects.create(
            **{
                key: value
                for key, value in self.valid_data.items()
                if key != "category"
            },
            organizer=self.organizer,
            category=self.category,
            status=Event.Status.COMPLETED,
        )

        serializer = EventSerializer(
            instance=event,
            data={"status": Event.Status.PUBLISHED},
            partial=True,
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("status", serializer.errors)

    def test_cancelled_event_cannot_return_to_draft(self):
        event = Event.objects.create(
            **{
                key: value
                for key, value in self.valid_data.items()
                if key != "category"
            },
            organizer=self.organizer,
            category=self.category,
            status=Event.Status.CANCELLED,
        )

        serializer = EventSerializer(
            instance=event,
            data={"status": Event.Status.DRAFT},
            partial=True,
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("status", serializer.errors)


    def test_valid_event_data(self):
        serializer = EventSerializer(data=self.valid_data)

        self.assertTrue(serializer.is_valid(), serializer.errors)

        event = serializer.save(organizer=self.organizer)

        self.assertEqual(event.title, "Developer Conference")
        self.assertEqual(event.organizer, self.organizer)
        self.assertEqual(event.status, Event.Status.DRAFT)

    def test_capacity_must_be_positive(self):
        data = {**self.valid_data, "capacity": 0}

        serializer = EventSerializer(data=data)

        self.assertFalse(serializer.is_valid())
        self.assertIn("capacity", serializer.errors)

    def test_end_datetime_must_be_after_start_datetime(self):
        data = {
            **self.valid_data,
            "end_datetime": self.start - timedelta(hours=1),
        }

        serializer = EventSerializer(data=data)

        self.assertFalse(serializer.is_valid())
        self.assertIn("end_datetime", serializer.errors)

    def test_inactive_category_is_rejected(self):
        self.category.is_active = False
        self.category.save()

        serializer = EventSerializer(data=self.valid_data)

        self.assertFalse(serializer.is_valid())
        self.assertIn("category", serializer.errors)

    def test_organizer_cannot_be_set_through_input(self):
        another_user = User.objects.create_user(
            email="another@example.com",
            password="Strong!Password92",
            role=User.Role.ORGANIZER,
        )

        data = {
            **self.valid_data,
            "organizer": another_user.id,
        }

        serializer = EventSerializer(data=data)

        self.assertTrue(serializer.is_valid(), serializer.errors)

        event = serializer.save(organizer=self.organizer)

        self.assertEqual(event.organizer, self.organizer)


class EventAPITests(APITestCase):

    def setUp(self):
        self.organizer = User.objects.create_user(
            email="organizer@example.com",
            password="Strong!Password92",
            role=User.Role.ORGANIZER,
        )

        self.another_organizer = User.objects.create_user(
            email="another@example.com",
            password="Strong!Password92",
            role=User.Role.ORGANIZER,
        )

        self.attendee = User.objects.create_user(
            email="attendee@example.com",
            password="Strong!Password92",
            role=User.Role.ATTENDEE,
        )

        self.admin = User.objects.create_user(
            email="admin@example.com",
            password="Strong!Password92",
            role=User.Role.ADMIN,
        )

        self.category = Category.objects.create(
            name="Technology",
            description="Technology events",
        )

        self.list_url = reverse("event-list")

    def create_event(
        self,
        organizer=None,
        status_value=Event.Status.DRAFT,
        is_active=True,
        title="Developer Conference",
        location="Aurangabad",
        category=None,
        start_datetime=None,
    ):
        start = start_datetime or (
            timezone.now() + timedelta(days=7)
        )

        return Event.objects.create(
            title=title,
            description="A technology conference",
            organizer=organizer or self.organizer,
            category=category or self.category,
            venue="Convention Center",
            location=location,
            start_datetime=start,
            end_datetime=start + timedelta(hours=2),
            capacity=200,
            status=status_value,
            is_active=is_active,
        )
    def test_search_events_by_title(self):
        matching_event = self.create_event(
            title="Python Developer Summit",
            status_value=Event.Status.PUBLISHED,
        )

        self.create_event(
            title="Java Conference",
            status_value=Event.Status.PUBLISHED,
        )

        response = self.client.get(
            self.list_url,
            {"search": "Python"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.get_response_event_ids(response),
            {matching_event.id},
        )

    def test_filter_events_by_location(self):
        matching_event = self.create_event(
            location="Pune",
            status_value=Event.Status.PUBLISHED,
        )

        self.create_event(
            location="Mumbai",
            status_value=Event.Status.PUBLISHED,
        )

        response = self.client.get(
            self.list_url,
            {"location": "Pune"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.get_response_event_ids(response),
            {matching_event.id},
        )

    def test_filter_events_by_category(self):
        second_category = Category.objects.create(
            name="Design",
        )

        matching_event = self.create_event(
            category=second_category,
            status_value=Event.Status.PUBLISHED,
        )

        self.create_event(
            category=self.category,
            status_value=Event.Status.PUBLISHED,
        )

        response = self.client.get(
            self.list_url,
            {"category": second_category.id},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.get_response_event_ids(response),
            {matching_event.id},
        )

    def test_filter_events_by_date_range(self):
        target_date = (
            timezone.localdate() + timedelta(days=10)
        )

        matching_event = self.create_event(
            status_value=Event.Status.PUBLISHED,
            start_datetime=timezone.make_aware(
                timezone.datetime(
                    target_date.year,
                    target_date.month,
                    target_date.day,
                    12,
                    0,
                )
            ),
        )

        self.create_event(
            status_value=Event.Status.PUBLISHED,
            start_datetime=timezone.now() + timedelta(days=20),
        )

        response = self.client.get(
            self.list_url,
            {
                "start_date": target_date.isoformat(),
                "end_date": target_date.isoformat(),
            },
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.get_response_event_ids(response),
            {matching_event.id},
        )

    def test_order_events_by_start_datetime(self):
        later_event = self.create_event(
            title="Later Event",
            status_value=Event.Status.PUBLISHED,
            start_datetime=timezone.now() + timedelta(days=20),
        )

        earlier_event = self.create_event(
            title="Earlier Event",
            status_value=Event.Status.PUBLISHED,
            start_datetime=timezone.now() + timedelta(days=10),
        )

        response = self.client.get(
            self.list_url,
            {"ordering": "start_datetime"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        returned_ids = [
            event["id"]
            for event in response.data["results"]
        ]

        self.assertEqual(
            returned_ids,
            [earlier_event.id, later_event.id],
        )

    def test_event_pagination(self):
        for number in range(12):
            self.create_event(
                title=f"Conference {number}",
                status_value=Event.Status.PUBLISHED,
            )

        response = self.client.get(
            self.list_url,
            {"page_size": 5},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 12)
        self.assertEqual(len(response.data["results"]), 5)
        self.assertIsNotNone(response.data["next"])

    def test_search_does_not_expose_private_drafts(self):
        self.create_event(
            title="Python Private Draft",
            status_value=Event.Status.DRAFT,
        )

        self.create_event(
            title="Python Public Conference",
            status_value=Event.Status.PUBLISHED,
        )

        response = self.client.get(
            self.list_url,
            {"search": "Python"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        returned_titles = {
            event["title"]
            for event in response.data["results"]
        }

        self.assertEqual(
            returned_titles,
            {"Python Public Conference"},
        )

    def get_response_event_ids(self, response):
        data = response.data

        if isinstance(data, dict):
            data = data["results"]

        return {event["id"] for event in data}

    def test_anonymous_users_only_see_public_events(self):
        public_event = self.create_event(
            status_value=Event.Status.PUBLISHED,
        )

        self.create_event(
            status_value=Event.Status.DRAFT,
            title="Private Draft",
        )

        self.create_event(
            status_value=Event.Status.PUBLISHED,
            is_active=False,
            title="Inactive Event",
        )

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.get_response_event_ids(response),
            {public_event.id},
        )

    def test_attendee_cannot_create_event(self):
        self.client.force_authenticate(user=self.attendee)

        response = self.client.post(
            self.list_url,
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_organizer_can_create_event(self):
        self.client.force_authenticate(user=self.organizer)

        start = timezone.now() + timedelta(days=10)

        payload = {
            "title": "Backend Engineering Summit",
            "description": "A backend engineering event",
            "organizer": self.another_organizer.id,
            "category": self.category.id,
            "venue": "Convention Center",
            "location": "Aurangabad",
            "start_datetime": start.isoformat(),
            "end_datetime": (
                start + timedelta(hours=3)
            ).isoformat(),
            "capacity": 150,
        }

        response = self.client.post(
            self.list_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        event = Event.objects.get(id=response.data["id"])

        # The server assigns the authenticated organizer.
        self.assertEqual(event.organizer, self.organizer)

        # New events start as drafts.
        self.assertEqual(event.status, Event.Status.DRAFT)

    def test_organizer_can_update_own_event(self):
        event = self.create_event()

        self.client.force_authenticate(user=self.organizer)

        response = self.client.patch(
            reverse("event-detail", kwargs={"pk": event.id}),
            {"title": "Updated Conference"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        event.refresh_from_db()
        self.assertEqual(event.title, "Updated Conference")


    def test_anonymous_users_cannot_see_organizer_email(self):
        event = self.create_event(status_value=Event.Status.PUBLISHED)
        response = self.client.get(
            reverse("event-detail", kwargs={"pk": event.id})
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNone(response.data["organizer_email"])

    def test_organizer_can_see_own_email(self):
        event = self.create_event()
        self.client.force_authenticate(user=self.organizer)
        response = self.client.get(
            reverse("event-detail", kwargs={"pk": event.id})
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["organizer_email"], self.organizer.email)

    def test_admin_can_see_organizer_email(self):
        event = self.create_event(status_value=Event.Status.PUBLISHED)
        self.client.force_authenticate(user=self.admin)
        response = self.client.get(
            reverse("event-detail", kwargs={"pk": event.id})
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["organizer_email"], self.organizer.email)

    def test_organizer_can_publish_own_draft_event(self):
        event = self.create_event(status_value=Event.Status.DRAFT)
        self.client.force_authenticate(user=self.organizer)
        response = self.client.patch(
            reverse("event-detail", kwargs={"pk": event.id}),
            {"status": Event.Status.PUBLISHED},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        event.refresh_from_db()
        self.assertEqual(event.status, Event.Status.PUBLISHED)
    def test_organizer_cannot_update_another_organizers_event(self):
        event = self.create_event(
            organizer=self.another_organizer,
            status_value=Event.Status.PUBLISHED,
        )

        self.client.force_authenticate(user=self.organizer)

        response = self.client.patch(
            reverse("event-detail", kwargs={"pk": event.id}),
            {"title": "Unauthorized Update"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_organizer_cannot_retrieve_another_organizers_draft(self):
        event = self.create_event(
            organizer=self.another_organizer,
            status_value=Event.Status.DRAFT,
        )

        self.client.force_authenticate(user=self.organizer)

        response = self.client.get(
            reverse("event-detail", kwargs={"pk": event.id}),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_organizer_can_see_own_drafts_and_public_events(self):
        own_draft = self.create_event(
            status_value=Event.Status.DRAFT,
        )

        public_event = self.create_event(
            organizer=self.another_organizer,
            status_value=Event.Status.PUBLISHED,
        )

        self.create_event(
            organizer=self.another_organizer,
            status_value=Event.Status.DRAFT,
            title="Another Organizer Draft",
        )

        self.client.force_authenticate(user=self.organizer)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertEqual(
            self.get_response_event_ids(response),
            {own_draft.id, public_event.id},
        )

    def test_organizer_delete_is_a_soft_delete(self):
        event = self.create_event()

        self.client.force_authenticate(user=self.organizer)

        response = self.client.delete(
            reverse("event-detail", kwargs={"pk": event.id}),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        event.refresh_from_db()

        # The database record still exists.
        self.assertTrue(
            Event.objects.filter(id=event.id).exists()
        )

        # But it is no longer active.
        self.assertFalse(event.is_active)

    def test_admin_can_see_all_events(self):
        own_event = self.create_event()

        another_event = self.create_event(
            organizer=self.another_organizer,
            status_value=Event.Status.DRAFT,
        )

        self.create_event(
            organizer=self.another_organizer,
            status_value=Event.Status.PUBLISHED,
            is_active=False,
            title="Inactive Event",
        )

        self.client.force_authenticate(user=self.admin)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertEqual(
            self.get_response_event_ids(response),
            {
                own_event.id,
                another_event.id,
                Event.objects.get(title="Inactive Event").id,
            },
        )
