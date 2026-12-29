from django import forms

from .models import Appointment


class AppointmentForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ['appointment_date', 'reason']
        labels = {
            'appointment_date': 'Date du rdv',
            'reason': 'Raison/Motif',
        }
        widgets = {
            'appointment_date': forms.DateTimeInput(
                attrs={'type': 'datetime-local'},
                format='%Y-%m-%dT%H:%M',
            ),
            'reason': forms.Textarea(attrs={'rows': 3}),
        }

    def clean_appointment_date(self):
        date = self.cleaned_data['appointment_date']
        taken = Appointment.objects.filter(
            doctor_id=self.instance.doctor_id,
            appointment_date=date,
        ).exclude(pk=self.instance.pk)
        if taken.exists():
            raise forms.ValidationError(
                'Ce médecin a déjà un rendez-vous à cette date.'
            )
        return date
