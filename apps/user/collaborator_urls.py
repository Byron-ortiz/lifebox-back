from django.urls import path

from apps.user.collaborator_views import CollaboratorListCreateView, MyCoursesView

urlpatterns = [
    path("", CollaboratorListCreateView.as_view(), name="collaborator-list-create"),  # GET y POST (Admin)
    path("my-courses/", MyCoursesView.as_view(), name="my-courses"),  # GET (Colaborador)
]
