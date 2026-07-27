from django.test import TestCase
from rest_framework.test import APIClient
from apps.user.models import User, Collaborator
from utils.model_factories import create_admin, create_organization

class CollaboratorCreationTestCase(TestCase):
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
    
    def test_create_collaborator_success(self):
        """Test: Admin puede crear un colaborador exitosamente"""
        response = self.client.post('/collaborator/', {
            'email': 'nuevo@test.com',
            'first_name': 'Nuevo',
            'last_name': 'Colaborador'
        })
        
        self.assertEqual(response.status_code, 201)
        self.assertIn('temporary_password', response.data)
        self.assertEqual(response.data['email'], 'nuevo@test.com')
        
        # Verificar que se creó en la BD
        self.assertTrue(User.objects.filter(email='nuevo@test.com').exists())
        self.assertTrue(Collaborator.objects.filter(user__email='nuevo@test.com').exists())
    
    def test_create_collaborator_duplicate_email(self):
        """Test: No se puede crear colaborador con email duplicado"""
        # Crear primer colaborador
        self.client.post('/collaborator/', {
            'email': 'duplicado@test.com',
            'first_name': 'Primero'
        })
        
        # Intentar crear segundo con mismo email
        response = self.client.post('/collaborator/', {
            'email': 'duplicado@test.com',
            'first_name': 'Segundo'
        })
        
        self.assertEqual(response.status_code, 400)
        self.assertIn('email', response.data)
    
    def test_create_collaborator_without_auth(self):
        """Test: Usuario no autenticado no puede crear colaboradores"""
        self.client.credentials()  # Remover token
        response = self.client.post('/collaborator/', {
            'email': 'test@test.com',
            'first_name': 'Test'
        })
        
        self.assertEqual(response.status_code, 401)