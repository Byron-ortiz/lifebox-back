from django.test import TestCase
from rest_framework.test import APIClient
from apps.course.models import Course
from utils.model_factories import create_admin, create_organization


class CourseCreationTestCase(TestCase):
    def setUp(self):
        """Configuración inicial para cada test"""
        self.client = APIClient()
        self.organization = create_organization(name="Test Org")
        self.admin = create_admin(organization=self.organization)
        
        # Login del admin para obtener token
        response = self.client.post('/user/login/', {
            'email': self.admin.user.email,
            'password': 'password123'
        })
        self.token = response.data['token']
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.token}')
    
    def test_create_course_success(self):
        """Test: Admin puede crear un curso exitosamente"""
        response = self.client.post('/course/', {
            'full_name': 'Python Avanzado',
            'description': 'Curso de Python nivel avanzado',
            'duration_hours': 40,
            'version': '1.0',
            'is_active': True
        })
        
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['full_name'], 'Python Avanzado')
        self.assertEqual(response.data['duration_hours'], 40)
        
        # Verificar que se creó en la BD
        self.assertTrue(Course.objects.filter(full_name='Python Avanzado').exists())
        
        # Verificar que tiene la organización correcta
        course = Course.objects.get(full_name='Python Avanzado')
        self.assertEqual(course.organization_id, self.organization.id)
    
    def test_create_course_short_name(self):
        """Test: No se puede crear curso con nombre muy corto"""
        response = self.client.post('/course/', {
            'full_name': 'AB',  # Solo 2 caracteres
            'duration_hours': 10,
            'version': '1.0'
        })
        
        self.assertEqual(response.status_code, 400)
        self.assertIn('full_name', response.data)
    
    def test_create_course_without_auth(self):
        """Test: Usuario no autenticado no puede crear cursos"""
        self.client.credentials()  # Remover token
        response = self.client.post('/course/', {
            'full_name': 'Test Course',
            'duration_hours': 10
        })
        
        self.assertEqual(response.status_code, 401)