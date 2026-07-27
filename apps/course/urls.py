from django.urls import path

from apps.course.views import CourseListCreateView, CourseEnrollmentSummaryView

urlpatterns = [
    path("", CourseListCreateView.as_view(), name="course-list-create"),  # GET y POST
    path("enrollments/", CourseEnrollmentSummaryView.as_view(), name="course-enrollments"),  # GET
]
