from django.test import TestCase
from rest_framework.test import APIClient
from apps.course.models import Course
from apps.course_collaborator.models import CourseCollaborator
from utils.model_factories import create_admin, create_organization, create_collaborator


class CourseCollaboratorAssignmentTestCase(TestCase):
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
        
        # Crear colaborador de prueba
        self.collaborator = create_collaborator(organization=self.organization)
        
        # Login del admin
        response = self.client.post('/user/login/', {
            'email': self.admin.user.email,
            'password': 'password123'
        })
        self.token = response.data['token']
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.token}')
    
    def test_assign_collaborator_to_course_success(self):
        """Test: Admin puede asignar colaborador a curso"""
        response = self.client.post('/course-collaborator/assign/', {
            'course_id': self.course.id,
            'collaborator_id': self.collaborator.id
        })
        
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['course']['id'], self.course.id)
        self.assertEqual(response.data['collaborator']['id'], self.collaborator.id)
        
        # Verificar en BD
        self.assertTrue(
            CourseCollaborator.objects.filter(
                course=self.course,
                collaborator=self.collaborator
            ).exists()
        )
    
    def test_assign_duplicate_fails(self):
        """Test: No se puede asignar el mismo colaborador dos veces"""
        # Primera asignación
        self.client.post('/course-collaborator/assign/', {
            'course_id': self.course.id,
            'collaborator_id': self.collaborator.id
        })
        
        # Segunda asignación (debe fallar)
        response = self.client.post('/course-collaborator/assign/', {
            'course_id': self.course.id,
            'collaborator_id': self.collaborator.id
        })
        
        self.assertEqual(response.status_code, 400)
    
    def test_assign_nonexistent_course(self):
        """Test: No se puede asignar a un curso que no existe"""
        response = self.client.post('/course-collaborator/assign/', {
            'course_id': 9999,  # ID que no existe
            'collaborator_id': self.collaborator.id
        })
        
        self.assertEqual(response.status_code, 400)
        self.assertIn('course_id', response.data)
    
    def test_assign_collaborator_from_different_organization(self):
        """Test: No se puede asignar colaborador de otra organización"""
        # Crear otra organización con colaborador
        other_org = create_organization(name="Other Org")
        other_collaborator = create_collaborator(
            organization=other_org,
            email="other@test.com"
        )
        
        # Intentar asignar colaborador de otra org al curso del admin
        response = self.client.post('/course-collaborator/assign/', {
            'course_id': self.course.id,
            'collaborator_id': other_collaborator.id
        })
        
        self.assertEqual(response.status_code, 400)
        self.assertIn('collaborator_id', response.data)
    
    def test_assign_without_auth(self):
        """Test: Usuario no autenticado no puede asignar"""
        self.client.credentials()  # Remover token
        response = self.client.post('/course-collaborator/assign/', {
            'course_id': self.course.id,
            'collaborator_id': self.collaborator.id
        })
        
        self.assertEqual(response.status_code, 401)
