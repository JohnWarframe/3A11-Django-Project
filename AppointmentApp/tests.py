from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from AccountApp.models import Doctor, Patient

from .models import Appointment


class AppointmentTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.doctor = Doctor.objects.create(
            username='doctor1', license_number='ABC123', phone='22123456'
        )
        cls.patient = Patient.objects.create(
            username='patient1',
            national_id='01234567',
            phone='55123456',
            birth_date=date(2000, 1, 1),
        )
        cls.admin = get_user_model().objects.create_superuser('boss')

    def build(self, days, **kwargs):
        return Appointment(
            doctor=self.doctor,
            patient=self.patient,
            reason='Consultation',
            appointment_date=timezone.now() + timedelta(days=days),
            **kwargs,
        )

    def test_defaults(self):
        rdv = self.build(1)
        rdv.full_clean()
        rdv.save()
        self.assertEqual(rdv.status, 'PENDING')
        self.assertEqual(rdv.duration_minutes, 30)

    def test_past_date_refused_on_creation(self):
        with self.assertRaises(ValidationError) as error:
            self.build(-1).full_clean()
        self.assertIn('appointment_date', error.exception.message_dict)

    def test_past_appointment_stays_editable(self):
        rdv = self.build(-1)
        rdv.save()
        rdv.status = 'CONFIRMED'
        rdv.full_clean()
        rdv.appointment_date -= timedelta(days=1)
        with self.assertRaises(ValidationError):
            rdv.full_clean()

    def test_duplicate_refused(self):
        rdv = self.build(1)
        rdv.save()
        duplicate = self.build(1)
        duplicate.appointment_date = rdv.appointment_date
        with self.assertRaises(ValidationError):
            duplicate.full_clean()
        with self.assertRaises(IntegrityError):
            duplicate.save()

    def test_prescription_must_be_pdf(self):
        with self.assertRaises(ValidationError):
            self.build(1, prescription='ordonnance.txt').full_clean()
        self.build(1, prescription='ordonnance.pdf').full_clean()

    def test_admin_actions(self):
        rdv = self.build(-1)
        rdv.save()
        self.client.force_login(self.admin)
        url = reverse('admin:AppointmentApp_appointment_changelist')
        for action, status in (
            ('confirm_appointments', 'CONFIRMED'),
            ('cancel_appointments', 'CANCELLED'),
        ):
            self.client.post(url, {'action': action, '_selected_action': [rdv.pk]})
            rdv.refresh_from_db()
            self.assertEqual(rdv.status, status)

    def test_admin_filters_and_search(self):
        for days in (-30, 0, 30):
            self.build(days).save()
        self.client.force_login(self.admin)
        url = reverse('admin:AppointmentApp_appointment_changelist')
        expected = {
            'periode=today': 1,
            'periode=week': 1,
            'periode=upcoming': 1,
            'q=01234567': 3,
            'q=ABC123': 3,
            'q=zzz': 0,
        }
        for query, count in expected.items():
            with self.subTest(query=query):
                response = self.client.get(f'{url}?{query}')
                self.assertEqual(response.context['cl'].result_count, count)
