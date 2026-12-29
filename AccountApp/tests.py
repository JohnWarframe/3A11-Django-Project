from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from AppointmentApp.models import Appointment

from .models import Doctor, Patient, Speciality


class AccountTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = get_user_model().objects.create_superuser('boss')
        cls.speciality = Speciality.objects.create(name='Cardiologie')
        cls.doctor = Doctor.objects.create(
            username='doctor1', license_number='ABC123', phone='22123456'
        )
        cls.patient = cls.create_patient('patient1', '01234567')
        cls.other = cls.create_patient('patient2', '07654321')
        start = timezone.now().replace(second=0, microsecond=0)
        cls.rdv = Appointment.objects.create(
            doctor=cls.doctor,
            patient=cls.patient,
            reason='Consultation',
            appointment_date=start + timedelta(days=1),
        )
        cls.confirmed = Appointment.objects.create(
            doctor=cls.doctor,
            patient=cls.patient,
            reason='Suivi',
            appointment_date=start + timedelta(days=2),
            status='CONFIRMED',
        )

    @staticmethod
    def create_patient(username, national_id):
        return Patient.objects.create(
            username=username,
            national_id=national_id,
            phone='55123456',
            birth_date=date(2000, 1, 1),
        )

    def form_data(self, value):
        return {
            'appointment_date': timezone.localtime(value).strftime('%Y-%m-%dT%H:%M'),
            'reason': 'Nouveau motif',
        }

    def test_field_validators(self):
        self.patient.phone = '123'
        self.patient.national_id = 'ABC'
        self.patient.birth_date = timezone.localdate()
        with self.assertRaises(ValidationError) as error:
            self.patient.full_clean(exclude=['password'])
        self.assertEqual(
            set(error.exception.message_dict), {'phone', 'national_id', 'birth_date'}
        )
        self.doctor.license_number = 'ABC'
        with self.assertRaises(ValidationError):
            self.doctor.full_clean(exclude=['password'])

    def test_public_pages(self):
        self.assertContains(self.client.get('/home/Ahmed/'), 'Hello, Ahmed!')
        self.assertContains(self.client.get(reverse('listSpecialties')), 'Cardiologie')
        url = reverse('detailsSpecialty', args=[self.speciality.pk])
        self.assertContains(self.client.get(url), 'Cardiologie')
        self.assertEqual(self.client.get('/specialties/999/').status_code, 404)

    def test_speciality_crud(self):
        self.client.force_login(self.admin)
        target = reverse('listSpecialties')
        response = self.client.post(reverse('createSpecialty'), {'name': 'Pédiatrie'})
        self.assertRedirects(response, target)
        created = Speciality.objects.get(name='Pédiatrie')
        url = reverse('updateSpeciality', args=[created.pk])
        self.assertContains(self.client.get(url), 'Pédiatrie')
        self.assertRedirects(self.client.post(url, {'name': 'Urologie'}), target)
        created.refresh_from_db()
        self.assertEqual(created.name, 'Urologie')
        url = reverse('deleteSpeciality', args=[created.pk])
        self.assertContains(self.client.get(url), 'Supprimer Urologie')
        self.assertRedirects(self.client.post(url), target)
        self.assertFalse(Speciality.objects.filter(pk=created.pk).exists())

    def test_speciality_edition_requires_permission(self):
        url = reverse('updateSpeciality', args=[self.speciality.pk])
        self.assertRedirects(self.client.get(url), f'/login/?next={url}')
        self.client.force_login(self.patient)
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_login_required(self):
        for name, args in (
            ('listepatients', []),
            ('listeRendezVousByPatient', [self.patient.pk]),
            ('updateRDVByPatient', [self.rdv.pk]),
            ('deleteRDVByPatient', [self.rdv.pk]),
        ):
            url = reverse(name, args=args)
            self.assertRedirects(self.client.get(url), f'/login/?next={url}')

    def test_login_and_logout(self):
        user = get_user_model().objects.create_user('reader', password='Test-Only-482')
        response = self.client.post(
            reverse('login'), {'username': user.username, 'password': 'Test-Only-482'}
        )
        self.assertRedirects(response, reverse('listepatients'))
        self.assertContains(self.client.get(reverse('listepatients')), 'Welcome reader')
        self.assertRedirects(self.client.post(reverse('logout')), reverse('login'))

    def test_patient_only_sees_own_data(self):
        self.client.force_login(self.other)
        response = self.client.get(reverse('listepatients'))
        self.assertEqual(list(response.context['patients']), [self.other])
        for name, pk in (
            ('listeRendezVousByPatient', self.patient.pk),
            ('updateRDVByPatient', self.rdv.pk),
            ('deleteRDVByPatient', self.rdv.pk),
        ):
            self.assertEqual(self.client.get(reverse(name, args=[pk])).status_code, 404)

    def test_doctor_sees_own_patients(self):
        self.client.force_login(self.doctor)
        response = self.client.get(reverse('listepatients'))
        self.assertEqual(list(response.context['patients']), [self.patient])

    def test_appointment_list_and_links(self):
        self.client.force_login(self.patient)
        url = reverse('listeRendezVousByPatient', args=[self.patient.pk])
        response = self.client.get(url)
        self.assertContains(response, 'Consultation')
        self.assertContains(response, 'Modifier RDV', count=1)
        self.assertContains(response, 'Supprimer RDV', count=2)

    def test_update_appointment(self):
        self.client.force_login(self.patient)
        url = reverse('updateRDVByPatient', args=[self.rdv.pk])
        date_value = self.rdv.appointment_date
        self.assertContains(
            self.client.get(url),
            timezone.localtime(date_value).strftime('%Y-%m-%dT%H:%M'),
        )
        response = self.client.post(url, self.form_data(date_value))
        self.assertRedirects(
            response, reverse('listeRendezVousByPatient', args=[self.patient.pk])
        )
        self.rdv.refresh_from_db()
        self.assertEqual(self.rdv.reason, 'Nouveau motif')
        self.assertEqual(self.rdv.appointment_date, date_value)

    def test_update_appointment_refusals(self):
        self.client.force_login(self.patient)
        url = reverse('updateRDVByPatient', args=[self.rdv.pk])
        for value in (
            self.confirmed.appointment_date,
            timezone.now() - timedelta(days=1),
        ):
            response = self.client.post(url, self.form_data(value))
            self.assertEqual(response.status_code, 200)
            self.assertIn('appointment_date', response.context['form'].errors)
        url = reverse('updateRDVByPatient', args=[self.confirmed.pk])
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_delete_appointment(self):
        self.client.force_login(self.patient)
        url = reverse('deleteRDVByPatient', args=[self.rdv.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertTrue(Appointment.objects.filter(pk=self.rdv.pk).exists())
        self.client.post(url)
        self.assertFalse(Appointment.objects.filter(pk=self.rdv.pk).exists())

    def test_admin_pages(self):
        self.client.force_login(self.admin)
        for model, obj in (
            ('user', self.admin),
            ('doctor', self.doctor),
            ('patient', self.patient),
            ('speciality', self.speciality),
        ):
            for url in (
                reverse(f'admin:AccountApp_{model}_changelist'),
                reverse(f'admin:AccountApp_{model}_add'),
                reverse(f'admin:AccountApp_{model}_change', args=[obj.pk]),
            ):
                with self.subTest(url=url):
                    self.assertEqual(self.client.get(url).status_code, 200)

    def test_business_ids_readonly_after_creation(self):
        self.client.force_login(self.admin)
        for model, obj, field in (
            ('doctor', self.doctor, 'license_number'),
            ('patient', self.patient, 'national_id'),
        ):
            add = self.client.get(reverse(f'admin:AccountApp_{model}_add'))
            change = self.client.get(
                reverse(f'admin:AccountApp_{model}_change', args=[obj.pk])
            )
            self.assertContains(add, f'name="{field}"')
            self.assertNotContains(change, f'name="{field}"')
