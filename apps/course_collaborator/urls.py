from django.urls import path

from apps.course_collaborator.views import (
    CourseCollaboratorAssignView,
    CourseEnrolledCollaboratorsView,
    CourseAvailableCollaboratorsView,
)

urlpatterns = [
    path("assign/", CourseCollaboratorAssignView.as_view(), name="course-collaborator-assign"),
    path("<int:course_id>/collaborators/", CourseEnrolledCollaboratorsView.as_view(), name="course-enrolled-collaborators"),
    path("<int:course_id>/available-collaborators/", CourseAvailableCollaboratorsView.as_view(), name="course-available-collaborators"),
]
