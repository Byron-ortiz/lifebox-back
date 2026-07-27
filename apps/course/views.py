from knox.auth import TokenAuthentication
from rest_framework import serializers
from rest_framework.generics import ListCreateAPIView, ListAPIView
from django.db.models import Count

from apps.course.models import Course
from utils.custom_permissions import IsAdmin


class CourseListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Course
        fields = [
            "id",
            "full_name",
            "description",
            "duration_hours",
            "version",
            "is_active",
            "created_at",
        ]

class CourseCreateSerializer(serializers.ModelSerializer):
    """
    Serializer para crear un nuevo curso.
    La organización se asigna automáticamente desde el admin autenticado.
    """
    class Meta:
        model = Course
        fields = [
            "full_name",
            "description",
            "duration_hours",
            "version",
            "is_active",
        ]
        # No incluimos 'organization' porque se asigna automáticamente
    
    def validate_full_name(self, value):
        """Validación opcional: evitar nombres vacíos o muy cortos"""
        if len(value.strip()) < 3:
            raise serializers.ValidationError(
                "El nombre del curso debe tener al menos 3 caracteres"
            )
        return value.strip()
    
    def create(self, validated_data):
        """
        Crea el curso asignando automáticamente la organización del admin.
        """
        # Obtener organización del admin autenticado
        organization = self.context['request'].user.admin_profile.organization
        
        # Crear el curso con la organización asignada
        course = Course.objects.create(
            organization=organization,
            **validated_data
        )
        
        return course


class CourseListCreateView(ListCreateAPIView):
    """
    Vista para listar (GET) y crear (POST) cursos.
    Solo accesible por usuarios admin.
    
    GET /course/ - Lista todos los cursos de la organización
    POST /course/ - Crea un nuevo curso
    """
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAdmin]
    
    def get_serializer_class(self):
        """Usa diferente serializer según el método HTTP"""
        if self.request.method == 'POST':
            return CourseCreateSerializer
        return CourseListSerializer
    
    def get_queryset(self):
        """Para GET - listar cursos de la organización"""
        organization = self.request.user.admin_profile.organization
        return Course.objects.filter(
            organization=organization,
            show=True,
        ).order_by("-created_at")


class CourseEnrollmentSummarySerializer(serializers.ModelSerializer):
    """
    Serializer para mostrar resumen de inscripciones por curso.
    Incluye el conteo de colaboradores asignados.
    """
    enrollment_count = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = Course
        fields = [
            "id",
            "full_name",
            "version",
            "enrollment_count",
        ]


class CourseEnrollmentSummaryView(ListAPIView):
    """
    Vista para listar el resumen de inscripciones por curso.
    Solo accesible por usuarios admin.
    
    GET /course/enrollments/ - Lista cursos con su cantidad de inscripciones
    
    Usa Django ORM aggregation con Count() para calcular la cantidad
    de colaboradores asignados a cada curso en una sola query.
    """
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAdmin]
    serializer_class = CourseEnrollmentSummarySerializer
    
    def get_queryset(self):
        """
        Retorna cursos con el conteo de inscripciones.
        Usa annotate() para agregar el campo enrollment_count.
        """
        organization = self.request.user.admin_profile.organization
        return Course.objects.filter(
            organization=organization,
            show=True,
        ).annotate(
            enrollment_count=Count('course_collaborators', distinct=True)
        ).order_by("-created_at")
