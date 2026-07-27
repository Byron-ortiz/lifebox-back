from knox.auth import TokenAuthentication
from rest_framework import serializers
from django.db import transaction
import secrets
from rest_framework.generics import ListCreateAPIView, ListAPIView
from apps.user.models import Collaborator, User
from utils.custom_permissions import IsAdmin, IsCollaborator


class CollaboratorListSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email")
    full_name = serializers.CharField(source="user.full_name")

    class Meta:
        model = Collaborator
        fields = ["id", "email", "full_name", "created_at"]


class CollaboratorCreateSerializer(serializers.Serializer):
    """
    Serializer para crear un nuevo colaborador.
    Crea tanto el User como el Collaborator en una transacción.
    """
    email = serializers.EmailField()
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    
    def validate_email(self, value):
        """Valida que el email no exista ya en la BD"""
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("Ya existe un usuario con este email")
        return value.lower()
    
    def create(self, validated_data):
        """
        Crea User + Collaborator en una transacción atómica.
        La organization se obtiene del contexto (request.user.admin_profile.organization)
        """
        # Generar contraseña temporal aleatoria
        temporary_password = secrets.token_urlsafe(12)  # 16 caracteres alfanuméricos
        
        # Obtener organización del admin autenticado
        organization = self.context['request'].user.admin_profile.organization
        
        with transaction.atomic():
            # 1. Crear User
            user = User.objects.create_user(
                email=validated_data['email'],
                password=temporary_password,
                first_name=validated_data['first_name'],
                last_name=validated_data.get('last_name', ''),
            )
            
            # 2. Crear Collaborator asociado
            collaborator = Collaborator.objects.create(
                user=user,
                organization=organization
            )
        
        # Agregar la contraseña temporal al objeto para devolverla en el response
        collaborator.temporary_password = temporary_password
        return collaborator
    
    def to_representation(self, instance):
        """
        Personaliza la respuesta JSON para incluir los datos relevantes
        """
        return {
            'id': instance.id,
            'user_id': instance.user.id,
            'email': instance.user.email,
            'first_name': instance.user.first_name,
            'last_name': instance.user.last_name,
            'full_name': instance.user.full_name,
            'temporary_password': getattr(instance, 'temporary_password', None),
            'organization_id': instance.organization_id,
            'created_at': instance.created_at,
        }


class CollaboratorListCreateView(ListCreateAPIView):
    """
    Vista para listar (GET) y crear (POST) colaboradores.
    Solo accesible por usuarios admin.
    
    GET /collaborator/ - Lista todos los colaboradores de la organización
    POST /collaborator/ - Crea un nuevo colaborador
    """
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAdmin]
    
    def get_serializer_class(self):
        """Usa diferente serializer según el método HTTP"""
        if self.request.method == 'POST':
            return CollaboratorCreateSerializer
        return CollaboratorListSerializer
    
    def get_queryset(self):
        """Para GET - listar colaboradores de la organización"""
        organization = self.request.user.admin_profile.organization
        return Collaborator.objects.filter(
            organization=organization,
            show=True,
        ).select_related("user")


class MyCoursesSerializer(serializers.Serializer):
    """
    Serializer para mostrar cursos asignados a un colaborador.
    Incluye información del curso y la fecha de asignación.
    """
    id = serializers.IntegerField(source='course.id')
    full_name = serializers.CharField(source='course.full_name')
    description = serializers.CharField(source='course.description')
    duration_hours = serializers.IntegerField(source='course.duration_hours')
    version = serializers.CharField(source='course.version')
    is_active = serializers.BooleanField(source='course.is_active')
    assigned_at = serializers.DateTimeField()
    

class MyCoursesView(ListAPIView):
    """
    Vista para que un colaborador vea sus cursos asignados.
    Solo accesible por usuarios colaborador.
    
    GET /collaborator/my-courses/ - Lista cursos asignados al colaborador autenticado
    
    El colaborador solo puede ver los cursos que le fueron asignados.
    No necesita especificar su ID, se obtiene automáticamente del token.
    """
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsCollaborator]
    serializer_class = MyCoursesSerializer
    
    def get_queryset(self):
        """
        Retorna los cursos asignados al colaborador autenticado.
        Usa CourseCollaborator para obtener tanto el curso como assigned_at.
        """
        from apps.course_collaborator.models import CourseCollaborator
        
        collaborator = self.request.user.collaborator_profile
        
        return CourseCollaborator.objects.filter(
            collaborator=collaborator,
            show=True,
            course__show=True,  # Solo cursos activos
        ).select_related('course').order_by('-assigned_at')