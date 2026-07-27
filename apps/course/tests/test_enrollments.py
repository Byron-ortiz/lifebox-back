from django.test import TestCase
from rest_framework.test import APIClient
from apps.course.models import Course
from apps.course_collaborator.models import CourseCollaborator
from utils.model_factories import create_admin, create_organization, create_collaborator


class CourseEnrollmentSummaryTestCase(TestCase):
    def setUp(self):
        """Configuración inicial para cada test"""
        self.client = APIClient()
        self.organization = create_organization(name="Test Org")
        self.admin = create_admin(organization=self.organization)
        
        # Crear cursos de prueba
        self.course1 = Course.objects.create(
            full_name="Python Básico",
            description="Introducción a Python",
            duration_hours=20,
            version="1.0",
            organization=self.organization
        )
        
        self.course2 = Course.objects.create(
            full_name="Django Avanzado",
            description="Django nivel avanzado",
            duration_hours=40,
            version="2.1",
            organization=self.organization
        )
        
        # Crear colaboradores
        self.collaborator1 = create_collaborator(
            organization=self.organization,
            email="collab1@test.com"
        )
        self.collaborator2 = create_collaborator(
            organization=self.organization,
            email="collab2@test.com"
        )
        self.collaborator3 = create_collaborator(
            organization=self.organization,
            email="collab3@test.com"
        )
        
        # Asignar colaboradores a cursos
        # course1 tiene 3 inscripciones
        CourseCollaborator.objects.create(course=self.course1, collaborator=self.collaborator1)
        CourseCollaborator.objects.create(course=self.course1, collaborator=self.collaborator2)
        CourseCollaborator.objects.create(course=self.course1, collaborator=self.collaborator3)
        
        # course2 tiene 1 inscripción
        CourseCollaborator.objects.create(course=self.course2, collaborator=self.collaborator1)
        
        # Login del admin
        response = self.client.post('/user/login/', {
            'email': self.admin.user.email,
            'password': 'password123'
        })
        self.token = response.data['token']
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.token}')
    
    def test_get_enrollment_summary(self):
        """Test: Admin puede obtener resumen de inscripciones"""
        response = self.client.get('/course/enrollments/')
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 2)  # 2 cursos
        
        # Verificar estructura de datos
        for course_data in response.data:
            self.assertIn('id', course_data)
            self.assertIn('full_name', course_data)
            self.assertIn('version', course_data)
            self.assertIn('enrollment_count', course_data)
        
        # Verificar conteos correctos
        course1_data = next(c for c in response.data if c['id'] == self.course1.id)
        course2_data = next(c for c in response.data if c['id'] == self.course2.id)
        
        self.assertEqual(course1_data['enrollment_count'], 3)
        self.assertEqual(course1_data['full_name'], 'Python Básico')
        self.assertEqual(course1_data['version'], '1.0')
        
        self.assertEqual(course2_data['enrollment_count'], 1)
        self.assertEqual(course2_data['full_name'], 'Django Avanzado')
        self.assertEqual(course2_data['version'], '2.1')
    
    def test_get_enrollment_summary_no_enrollments(self):
        """Test: Cursos sin inscripciones muestran count = 0"""
        # Crear curso sin colaboradores
        course3 = Course.objects.create(
            full_name="React Básico",
            description="Introducción a React",
            duration_hours=30,
            version="1.0",
            organization=self.organization
        )
        
        response = self.client.get('/course/enrollments/')
        
        self.assertEqual(response.status_code, 200)
        course3_data = next(c for c in response.data if c['id'] == course3.id)
        self.assertEqual(course3_data['enrollment_count'], 0)
    
    def test_get_enrollment_summary_without_auth(self):
        """Test: Usuario no autenticado no puede ver inscripciones"""
        self.client.credentials()  # Remover token
        response = self.client.get('/course/enrollments/')
        
        self.assertEqual(response.status_code, 401)
    
    def test_enrollment_summary_only_shows_own_organization(self):
        """Test: Admin solo ve cursos de su organización"""
        # Crear otra organización con cursos
        other_org = create_organization(name="Other Org")
        other_course = Course.objects.create(
            full_name="Course from other org",
            duration_hours=10,
            version="1.0",
            organization=other_org
        )
        
        response = self.client.get('/course/enrollments/')
        
        # No debe incluir el curso de otra organización
        course_ids = [c['id'] for c in response.data]
        self.assertNotIn(other_course.id, course_ids)
        self.assertEqual(len(response.data), 2)  # Solo los 2 cursos originales
