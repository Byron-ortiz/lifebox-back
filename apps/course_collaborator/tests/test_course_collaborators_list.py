from django.test import TestCase
from rest_framework.test import APIClient
from apps.course.models import Course
from apps.course_collaborator.models import CourseCollaborator
from utils.model_factories import create_admin, create_organization, create_collaborator


class CourseCollaboratorsListTestCase(TestCase):
    def setUp(self):
        """Configuración inicial para cada test"""
        self.client = APIClient()
        self.organization = create_organization(name="Test Org")
        self.admin = create_admin(organization=self.organization)
        
        # Crear curso de prueba
        self.course = Course.objects.create(
            full_name="Python 101",
            description="Curso básico",
            duration_hours=20,
            version="1.0",
            organization=self.organization
        )
        
        # Crear colaboradores
        self.collaborator1 = create_collaborator(
            organization=self.organization,
            email="enrolled1@test.com"
        )
        self.collaborator2 = create_collaborator(
            organization=self.organization,
            email="enrolled2@test.com"
        )
        self.collaborator3 = create_collaborator(
            organization=self.organization,
            email="available@test.com"
        )
        
        # Asignar solo collaborator1 y collaborator2 al curso
        CourseCollaborator.objects.create(course=self.course, collaborator=self.collaborator1)
        CourseCollaborator.objects.create(course=self.course, collaborator=self.collaborator2)
        
        # collaborator3 queda sin asignar (disponible)
        
        # Login del admin
        response = self.client.post('/user/login/', {
            'email': self.admin.user.email,
            'password': 'password123'
        })
        self.token = response.data['token']
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.token}')
    
    def test_get_enrolled_collaborators(self):
        """Test: Admin puede ver colaboradores inscritos en un curso"""
        response = self.client.get(f'/course-collaborator/{self.course.id}/collaborators/')
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 2)  # Solo 2 inscritos
        
        # Verificar estructura de datos
        for collab_data in response.data:
            self.assertIn('id', collab_data)
            self.assertIn('email', collab_data)
            self.assertIn('full_name', collab_data)
            self.assertIn('assigned_at', collab_data)
        
        # Verificar que están los correctos
        emails = [c['email'] for c in response.data]
        self.assertIn('enrolled1@test.com', emails)
        self.assertIn('enrolled2@test.com', emails)
        self.assertNotIn('available@test.com', emails)
    
    def test_get_available_collaborators(self):
        """Test: Admin puede ver colaboradores disponibles para asignar"""
        response = self.client.get(f'/course-collaborator/{self.course.id}/available-collaborators/')
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)  # Solo 1 disponible
        
        # Verificar estructura de datos
        collab_data = response.data[0]
        self.assertIn('id', collab_data)
        self.assertIn('email', collab_data)
        self.assertIn('full_name', collab_data)
        self.assertNotIn('assigned_at', collab_data)  # No tiene assigned_at porque no está inscrito
        
        # Verificar que es el correcto
        self.assertEqual(collab_data['email'], 'available@test.com')
        self.assertEqual(collab_data['id'], self.collaborator3.id)
    
    def test_enrolled_collaborators_empty_course(self):
        """Test: Curso sin inscripciones retorna lista vacía"""
        # Crear curso sin colaboradores
        empty_course = Course.objects.create(
            full_name="Empty Course",
            duration_hours=10,
            version="1.0",
            organization=self.organization
        )
        
        response = self.client.get(f'/course-collaborator/{empty_course.id}/collaborators/')
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 0)
    
    def test_available_collaborators_all_enrolled(self):
        """Test: Si todos están inscritos, retorna lista vacía"""
        # Inscribir al último colaborador disponible
        CourseCollaborator.objects.create(course=self.course, collaborator=self.collaborator3)
        
        response = self.client.get(f'/course-collaborator/{self.course.id}/available-collaborators/')
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 0)
    
    def test_get_collaborators_without_auth(self):
        """Test: Usuario no autenticado no puede ver colaboradores"""
        self.client.credentials()  # Remover token
        
        response = self.client.get(f'/course-collaborator/{self.course.id}/collaborators/')
        self.assertEqual(response.status_code, 401)
        
        response = self.client.get(f'/course-collaborator/{self.course.id}/available-collaborators/')
        self.assertEqual(response.status_code, 401)
    
    def test_get_collaborators_different_organization(self):
        """Test: Admin no puede ver colaboradores de cursos de otra organización"""
        # Crear otra organización con curso
        other_org = create_organization(name="Other Org")
        other_course = Course.objects.create(
            full_name="Other Course",
            duration_hours=10,
            version="1.0",
            organization=other_org
        )
        
        # Intentar acceder al curso de otra organización
        response = self.client.get(f'/course-collaborator/{other_course.id}/collaborators/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 0)  # No retorna error, solo lista vacía
        
        response = self.client.get(f'/course-collaborator/{other_course.id}/available-collaborators/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 0)
