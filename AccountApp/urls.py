from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path
from django.views.generic import RedirectView

from .views import (
    AddSpecialtyView,
    DeleteAppointment,
    DeleteSpecialityView,
    DetailsSpecialty,
    Home,
    ListPatient,
    ListSpecialtyView,
    MesRdvs,
    UpdateRdvView,
    UpdateSpecialityView,
)

urlpatterns = [
    path('', RedirectView.as_view(pattern_name='listSpecialties')),
    path('home/', Home, name='home'),
    path('home/<str:name>/', Home, name='homeName'),
    path('specialties/', ListSpecialtyView.as_view(), name='listSpecialties'),
    path('specialties/create/', AddSpecialtyView.as_view(), name='createSpecialty'),
    path('specialties/<int:id>/', DetailsSpecialty, name='detailsSpecialty'),
    path(
        'specialities/<int:pk>/update/',
        UpdateSpecialityView.as_view(),
        name='updateSpeciality',
    ),
    path(
        'specialities/<int:pk>/delete/',
        DeleteSpecialityView.as_view(),
        name='deleteSpeciality',
    ),
    path('patients/', ListPatient.as_view(), name='listepatients'),
    path(
        'patients/<int:user_id>/rendezvous',
        MesRdvs.as_view(),
        name='listeRendezVousByPatient',
    ),
    path(
        'patients/<int:pk>/rendezvous/update',
        UpdateRdvView.as_view(),
        name='updateRDVByPatient',
    ),
    path(
        'patients/<int:pk>/rendezvous/delete',
        DeleteAppointment.as_view(),
        name='deleteRDVByPatient',
    ),
    path(
        'login/',
        LoginView.as_view(template_name='accounts/login_form.html'),
        name='login',
    ),
    path('logout/', LogoutView.as_view(), name='logout'),
]
