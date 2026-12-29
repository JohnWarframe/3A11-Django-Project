from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.db.models import Q
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from AppointmentApp.forms import AppointmentForm
from AppointmentApp.models import Appointment

from .models import Patient, Speciality


def Home(request, name=None):
    if name:
        return HttpResponse(f'Hello, {name}!', content_type='text/plain')
    return HttpResponse('Hello, welcome to the Home page!')


class ListSpecialtyView(ListView):
    model = Speciality
    template_name = 'accounts/list_specialty.html'
    context_object_name = 'specialties'


def DetailsSpecialty(request, id):
    try:
        specialty = Speciality.objects.get(pk=id)
    except Speciality.DoesNotExist:
        raise Http404('Spécialité inexistante')
    return render(
        request,
        'accounts/details_specialty.html',
        {'specialty': specialty},
    )


class AddSpecialtyView(PermissionRequiredMixin, CreateView):
    permission_required = 'AccountApp.add_speciality'
    model = Speciality
    fields = ['name']
    template_name = 'accounts/form.html'
    success_url = reverse_lazy('listSpecialties')


class UpdateSpecialityView(PermissionRequiredMixin, UpdateView):
    permission_required = 'AccountApp.change_speciality'
    model = Speciality
    fields = ['name']
    template_name = 'accounts/form.html'
    success_url = reverse_lazy('listSpecialties')


class DeleteSpecialityView(PermissionRequiredMixin, DeleteView):
    permission_required = 'AccountApp.delete_speciality'
    model = Speciality
    template_name = 'accounts/confirm_delete.html'
    success_url = reverse_lazy('listSpecialties')


def visible_patients(user):
    if user.has_perm('AccountApp.view_patient'):
        return Patient.objects.all()
    return Patient.objects.filter(
        Q(pk=user.pk) | Q(appointment__doctor_id=user.pk)
    ).distinct()


def visible_appointments(user, permission):
    if user.has_perm(permission):
        return Appointment.objects.all()
    return Appointment.objects.filter(
        Q(patient_id=user.pk) | Q(doctor_id=user.pk)
    )


class ListPatient(LoginRequiredMixin, ListView):
    template_name = 'accounts/liste_patient.html'
    context_object_name = 'patients'

    def get_queryset(self):
        return visible_patients(self.request.user).order_by('last_name', 'first_name')


class MesRdvs(LoginRequiredMixin, ListView):
    template_name = 'accounts/RendezVousbyPatient.html'
    context_object_name = 'listerendezvous'

    def get_queryset(self):
        user = self.request.user
        self.patient = get_object_or_404(
            visible_patients(user), pk=self.kwargs['user_id']
        )
        return visible_appointments(
            user, 'AppointmentApp.view_appointment'
        ).filter(patient=self.patient).select_related('doctor')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        context['patient'] = self.patient
        context['editable_ids'] = set(
            visible_appointments(user, 'AppointmentApp.change_appointment')
            .filter(patient=self.patient)
            .values_list('pk', flat=True)
        )
        context['deletable_ids'] = set(
            visible_appointments(user, 'AppointmentApp.delete_appointment')
            .filter(patient=self.patient)
            .values_list('pk', flat=True)
        )
        return context


class UpdateRdvView(LoginRequiredMixin, UpdateView):
    form_class = AppointmentForm
    template_name = 'accounts/rdv_patient_form.html'

    def get_queryset(self):
        return visible_appointments(
            self.request.user, 'AppointmentApp.change_appointment'
        ).filter(status=Appointment.Status.PENDING)

    def get_success_url(self):
        return reverse(
            'listeRendezVousByPatient', args=[self.object.patient_id]
        )


class DeleteAppointment(LoginRequiredMixin, DeleteView):
    template_name = 'accounts/confirm_rdv.html'

    def get_queryset(self):
        return visible_appointments(
            self.request.user, 'AppointmentApp.delete_appointment'
        )

    def get_success_url(self):
        return reverse(
            'listeRendezVousByPatient', args=[self.object.patient_id]
        )
