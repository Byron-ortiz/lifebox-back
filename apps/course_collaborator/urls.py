from django.urls import path

from apps.course_collaborator.views import CourseCollaboratorAssignView

urlpatterns = [
    path("assign/", CourseCollaboratorAssignView.as_view(), name="course-collaborator-assign"),
]
