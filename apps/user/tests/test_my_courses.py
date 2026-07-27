from django.test import TestCase
from rest_framework.test import APIClient
from apps.course.models import Course
from apps.course_collaborator.models import CourseCollaborator
from utils.model_factories import create_admin, create_organization, create_collaborator


class MyCoursesTestCase(TestCase):
    def setUp(self):
        """Configuración inicial para cada test"""
        self.client = APIClient()
        self.organization = create_organization(name="Test Org")
        
        # Crear cursos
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
        
        self.course3 = Course.objects.create(
            full_name="React Fundamentals",
            description="Introducción a React",
            duration_hours=30,
            version="1.5",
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
        
        # Asignar cursos
        # collaborator1 tiene 2 cursos
        CourseCollaborator.objects.create(course=self.course1, collaborator=self.collaborator1)
        CourseCollaborator.objects.create(course=self.course2, collaborator=self.collaborator1)
        
        # collaborator2 tiene 1 curso
        CourseCollaborator.objects.create(course=self.course3, collaborator=self.collaborator2)
    
    def test_collaborator_can_see_own_courses(self):
        """Test: Colaborador puede ver sus propios cursos"""
        # Login como collaborator1
        response = self.client.post('/user/login/', {
            'email': 'collab1@test.com',
            'password': 'password123'
        })
        token = response.data['token']
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token}')
        
        # Obtener mis cursos
        response = self.client.get('/collaborator/my-courses/')
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 2)  # Solo 2 cursos
        
        # Verificar estructura de datos
        for course_data in response.data:
            self.assertIn('id', course_data)
            self.assertIn('full_name', course_data)
            self.assertIn('description', course_data)
            self.assertIn('duration_hours', course_data)
            self.assertIn('version', course_data)
            self.assertIn('is_active', course_data)
            self.assertIn('assigned_at', course_data)
        
        # Verificar que son los cursos correctos
        course_names = [c['full_name'] for c in response.data]
        self.assertIn('Python Básico', course_names)
        self.assertIn('Django Avanzado', course_names)
        self.assertNotIn('React Fundamentals', course_names)
    
    def test_collaborator_only_sees_own_courses(self):
        """Test: Colaborador NO puede ver cursos de otros colaboradores"""
        # Login como collaborator2
        response = self.client.post('/user/login/', {
            'email': 'collab2@test.com',
            'password': 'password123'
        })
        token = response.data['token']
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token}')
        
        # Obtener mis cursos
        response = self.client.get('/collaborator/my-courses/')
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)  # Solo 1 curso
        
        # Verificar que es el curso correcto
        self.assertEqual(response.data[0]['full_name'], 'React Fundamentals')
        self.assertNotEqual(response.data[0]['full_name'], 'Python Básico')
    
    def test_collaborator_with_no_courses(self):
        """Test: Colaborador sin cursos recibe lista vacía"""
        # Crear colaborador sin cursos asignados
        collaborator3 = create_collaborator(
            organization=self.organization,
            email="collab3@test.com"
        )
        
        # Login
        response = self.client.post('/user/login/', {
            'email': 'collab3@test.com',
            'password': 'password123'
        })
        token = response.data['token']
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token}')
        
        # Obtener mis cursos
        response = self.client.get('/collaborator/my-courses/')
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 0)
    
    def test_admin_cannot_access_my_courses(self):
        """Test: Admin no puede acceder al endpoint de colaborador"""
        admin = create_admin(organization=self.organization)
        
        # Login como admin
        response = self.client.post('/user/login/', {
            'email': admin.user.email,
            'password': 'password123'
        })
        token = response.data['token']
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token}')
        
        # Intentar acceder a my-courses
        response = self.client.get('/collaborator/my-courses/')
        
        # Debe ser 403 Forbidden porque el admin no tiene collaborator_profile
        self.assertEqual(response.status_code, 403)
    
    def test_unauthenticated_cannot_access(self):
        """Test: Usuario no autenticado no puede acceder"""
        response = self.client.get('/collaborator/my-courses/')
        
        self.assertEqual(response.status_code, 401)
    
    def test_courses_ordered_by_assigned_at(self):
        """Test: Cursos se ordenan por fecha de asignación (más reciente primero)"""
        # Login como collaborator1
        response = self.client.post('/user/login/', {
            'email': 'collab1@test.com',
            'password': 'password123'
        })
        token = response.data['token']
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token}')
        
        # Obtener mis cursos
        response = self.client.get('/collaborator/my-courses/')
        
        self.assertEqual(response.status_code, 200)
        
        # Verificar que están ordenados por assigned_at descendente
        # El último asignado (course2) debe aparecer primero
        self.assertEqual(response.data[0]['full_name'], 'Django Avanzado')
        self.assertEqual(response.data[1]['full_name'], 'Python Básico')
    
    def test_inactive_courses_not_shown(self):
        """Test: Cursos con show=False no aparecen"""
        # Login como collaborator1
        response = self.client.post('/user/login/', {
            'email': 'collab1@test.com',
            'password': 'password123'
        })
        token = response.data['token']
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token}')
        
        # Marcar course1 como no visible
        self.course1.show = False
        self.course1.save()
        
        # Obtener mis cursos
        response = self.client.get('/collaborator/my-courses/')
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)  # Solo 1 curso visible
        self.assertEqual(response.data[0]['full_name'], 'Django Avanzado')
