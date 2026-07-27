from knox.auth import TokenAuthentication
from rest_framework import serializers, status
from rest_framework.generics import CreateAPIView, ListAPIView
from rest_framework.response import Response
from django.db import IntegrityError
from django.db.models import Q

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


class EnrolledCollaboratorSerializer(serializers.ModelSerializer):
    """
    Serializer para mostrar colaboradores inscritos en un curso.
    """
    id = serializers.IntegerField(source='collaborator.id')
    email = serializers.EmailField(source='collaborator.user.email')
    full_name = serializers.CharField(source='collaborator.user.full_name')
    assigned_at = serializers.DateTimeField()
    
    class Meta:
        model = CourseCollaborator
        fields = ['id', 'email', 'full_name', 'assigned_at']


class CourseEnrolledCollaboratorsView(ListAPIView):
    """
    Vista para listar colaboradores inscritos en un curso específico.
    Solo accesible por usuarios admin.
    
    GET /course/{course_id}/collaborators/
    
    Retorna la lista de colaboradores que están inscritos en el curso.
    """
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAdmin]
    serializer_class = EnrolledCollaboratorSerializer
    
    def get_queryset(self):
        """
        Retorna los colaboradores inscritos en el curso especificado.
        Valida que el curso pertenezca a la organización del admin.
        """
        course_id = self.kwargs.get('course_id')
        organization = self.request.user.admin_profile.organization
        
        # Verificar que el curso existe y pertenece a la organización
        try:
            course = Course.objects.get(
                id=course_id,
                organization=organization,
                show=True
            )
        except Course.DoesNotExist:
            return CourseCollaborator.objects.none()
        
        return CourseCollaborator.objects.filter(
            course=course,
            show=True
        ).select_related('collaborator__user').order_by('-assigned_at')


class AvailableCollaboratorSerializer(serializers.ModelSerializer):
    """
    Serializer para colaboradores disponibles (no inscritos en un curso).
    """
    email = serializers.EmailField(source='user.email')
    full_name = serializers.CharField(source='user.full_name')
    
    class Meta:
        model = Collaborator
        fields = ['id', 'email', 'full_name']


class CourseAvailableCollaboratorsView(ListAPIView):
    """
    Vista para listar colaboradores disponibles para asignar a un curso.
    Solo accesible por usuarios admin.
    
    GET /course/{course_id}/available-collaborators/
    
    Retorna colaboradores de la organización que NO están inscritos en el curso.
    Útil para llenar dropdowns al asignar nuevos colaboradores.
    """
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAdmin]
    serializer_class = AvailableCollaboratorSerializer
    
    def get_queryset(self):
        """
        Retorna colaboradores que NO están inscritos en el curso.
        Usa exclude con subquery para filtrar eficientemente.
        """
        course_id = self.kwargs.get('course_id')
        organization = self.request.user.admin_profile.organization
        
        # Verificar que el curso existe y pertenece a la organización
        try:
            course = Course.objects.get(
                id=course_id,
                organization=organization,
                show=True
            )
        except Course.DoesNotExist:
            return Collaborator.objects.none()
        
        # Obtener IDs de colaboradores ya inscritos en el curso
        enrolled_ids = CourseCollaborator.objects.filter(
            course=course,
            show=True
        ).values_list('collaborator_id', flat=True)
        
        # Retornar colaboradores de la organización que NO están en enrolled_ids
        return Collaborator.objects.filter(
            organization=organization,
            show=True
        ).exclude(
            id__in=enrolled_ids
        ).select_related('user').order_by('user__first_name')
