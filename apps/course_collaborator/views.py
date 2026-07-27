from knox.auth import TokenAuthentication
from rest_framework import serializers, status
from rest_framework.generics import CreateAPIView
from rest_framework.response import Response
from django.db import IntegrityError

from apps.course.models import Course
from apps.course_collaborator.models import CourseCollaborator
from apps.user.models import Collaborator
from utils.custom_permissions import IsAdmin


class CourseCollaboratorAssignSerializer(serializers.Serializer):
    """
    Serializer para asignar un colaborador a un curso.
    Valida que ambos existan y pertenezcan a la organización del admin.
    """
    course_id = serializers.IntegerField()
    collaborator_id = serializers.IntegerField()
    
    def validate_course_id(self, value):
        """Valida que el curso exista y pertenezca a la organización del admin"""
        try:
            organization = self.context['request'].user.admin_profile.organization
            course = Course.objects.get(
                id=value,
                organization=organization,
                show=True
            )
            return value
        except Course.DoesNotExist:
            raise serializers.ValidationError(
                "El curso no existe o no pertenece a tu organización"
            )
    
    def validate_collaborator_id(self, value):
        """Valida que el colaborador exista y pertenezca a la organización del admin"""
        try:
            organization = self.context['request'].user.admin_profile.organization
            collaborator = Collaborator.objects.get(
                id=value,
                organization=organization,
                show=True
            )
            return value
        except Collaborator.DoesNotExist:
            raise serializers.ValidationError(
                "El colaborador no existe o no pertenece a tu organización"
            )
    
    def validate(self, attrs):
        """
        Validación global: verifica que no exista ya la asignación.
        Se ejecuta DESPUÉS de validate_course_id y validate_collaborator_id.
        """
        course_id = attrs.get('course_id')
        collaborator_id = attrs.get('collaborator_id')
        
        # Verificar si ya existe la asignación
        if CourseCollaborator.objects.filter(
            course_id=course_id,
            collaborator_id=collaborator_id,
            show=True
        ).exists():
            raise serializers.ValidationError(
                "Este colaborador ya está asignado a este curso"
            )
        
        return attrs
    
    def create(self, validated_data):
        """
        Crea la asignación curso-colaborador.
        No necesita transaction.atomic() porque es un solo INSERT.
        """
        course_collaborator = CourseCollaborator.objects.create(
            course_id=validated_data['course_id'],
            collaborator_id=validated_data['collaborator_id']
        )
        return course_collaborator
    
    def to_representation(self, instance):
        """
        Personaliza la respuesta para incluir información útil del curso y colaborador.
        """
        return {
            'id': instance.id,
            'course': {
                'id': instance.course.id,
                'full_name': instance.course.full_name,
                'version': instance.course.version,
            },
            'collaborator': {
                'id': instance.collaborator.id,
                'email': instance.collaborator.user.email,
                'full_name': instance.collaborator.user.full_name,
            },
            'assigned_at': instance.assigned_at,
            'created_at': instance.created_at,
        }


class CourseCollaboratorAssignView(CreateAPIView):
    """
    Vista para asignar un colaborador a un curso.
    Solo accesible por usuarios admin.
    
    POST /course-collaborator/assign/
    Body: { "course_id": 1, "collaborator_id": 3 }
    """
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAdmin]
    serializer_class = CourseCollaboratorAssignSerializer
    
    def create(self, request, *args, **kwargs):
        """
        Sobrescribimos create() para manejar el IntegrityError del UniqueConstraint.
        Esto es una capa extra de seguridad por si la validación del serializer falla.
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            self.perform_create(serializer)
            headers = self.get_success_headers(serializer.data)
            return Response(
                serializer.data,
                status=status.HTTP_201_CREATED,
                headers=headers
            )
        except IntegrityError:
            # Si el UniqueConstraint se viola a nivel de BD
            return Response(
                {'error': 'Esta asignación ya existe'},
                status=status.HTTP_400_BAD_REQUEST
            )
