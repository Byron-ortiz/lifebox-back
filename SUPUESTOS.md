# Archivo de supuestos de las soluciones

### Preámbulo e Implementación


Para poder trabajar con el repositorio dado que no estaba tan familiarizado con el stack le pedí a cloud que me hicera una especie de guía por los módulos más importantes del código, con esto fui capaz de identificar qué archivos tenía que modificar y más o menos que archivos podía trabajar, así fui en orden implementando algunos de los requerimientos de la forma que más me hacía sentido.

Los archivos principales por modificar fueron los views/urls de los endpoints, las carpetas tests para ir porbando funcionalidad de forma incremental y el archivo urls en la carpeta academy. 

El proyecto lo trabajé en mi computador personal, por lo que utilicé windows con el editor vs-code, no añadí ningún módulo extra, así debería funcionar bajo los mismos requerimientos originales expuestos en el [readme](./README.md) para correr el proyecto en windows.

### Detalles Implementación Backend
##### Admin Tasks

En todas estas tareas se reutilizó la lógica que aisla las vistas de admin que ya estaba implementada a través de los tokens.

1. Implementación de creación de usuarios/colaboradores, aquí los usuarios nuevos creados heredaban la organización del admin, dado que es la única forma de crear usuarios por ahora eso está bien y me permite probar de forma incremental las funciones que se crearán luego. Se cambia el tipo de la clase de la vista (`ListCreateApiView`) que permite hacer GET y POST dado que así mantenemos la estructura y podemos diferenciar entre POST y GET del endpoint /collaborator, con una listamos los colaboradores de la organización, con la otra creamos un nuevo usuario.

2. Implementación de creación de cursos, también hereda la organización por ahoro. Se cambió la clase también para poder hacer POST y GET del endpoint /courses (`ListCreateApiView`) de esta forma podemos listar los cursos y crearlos en sólo un endpoint.

3. Implementación de asignación de cursos a colaboraadores por parte del administrador. En esta etapa se debía poder hacer insert a la tabla ya implementada llamada course_collaborator, por lo que se modificó la view y la url correspondiente, dejando disponible el endpoint POST /assign. Aquí se hizo varias verificaciones para limitar asignamientos erroneos, verificación de usuario/curso existente, pertenencia a la organización y restricción de unicidad.

4. Implementación de endpoints que permitan hacer un resumen de inscripciones en el endpoint de enrollments, se enlista la cantidad de inscripciones por cursos, su versión y nombre. Para esto se extendió el archivo apps/courses/urls.py apps/courses/views.py añadiendo el módulo `from django.db.models import Count` que nos permite contar sobre los registros del modelo al hacer el cruce con course_collaborators. También se implementaron endpoints que nos permiten listar personas que no pertenecen a un curso y personas que pertenecen al curso para una vista un poco más detallada en el front tanto al asignar como al ver el resumen.

#### Collaborator Tasks

1. Se implementó el requerimiento de poder visualizar los cursos asignados a un colaborador, para esto se modificó los archivos `collaborator_urls.py` y `collaborator_views.py`.
2. Adicionalmente en el frontend se muestra toda la información disponible del curso y se deja un placeholder que muestra más detalles del mismo, donde podría implementarse una ficha técnica más detallada o otro tipo de contenido.
3. Se muestra también un resumen de los cursos inscritos del colaborador.

### Decisiones Técnicas y Arquitectónicas

#### Optimización de Performance
- **Prevención de N+1 queries**: Uso estratégico de `select_related()` y `prefetch_related()` en consultas con relaciones.
- **Agregaciones en base de datos**: Uso de `Count()` para cálculos de enrollments directamente en SQL.
- **Ordenamiento eficiente**: Indexación implícita en campos de fecha para ordenamiento descendente.

#### Integridad de Datos
- **Transacciones atómicas**: Uso de `transaction.atomic()` en operaciones que crean múltiples registros (User + Collaborator).
- **Validación a múltiples niveles**: Validaciones en serializer + base de datos (UniqueConstraint) para evitar datos duplicados.
- **Context propagation**: Paso automático de contexto (request, admin) a serializers para validaciones organizacionales.


### Supuestos y Limitaciones Conocidas

#### Escalabilidad
- **Paginación**: No implementada en esta iteración. En producción con >100 colaboradores o cursos, se recomienda implementar `PageNumberPagination` de DRF en endpoints de listado.
- **Búsqueda y filtros**: Los endpoints actuales retornan todos los registros visibles. Para casos de uso con gran volumen, se recomienda implementar `SearchFilter` y `DjangoFilterBackend`.

#### Gestión de Contraseñas
- **Generación automática**: Las contraseñas se generan con `secrets.token_urlsafe(12)` (seguro criptográficamente) y se retornan una única vez al admin.
- **Responsabilidad**: El admin debe comunicar la contraseña al colaborador de forma segura.
- **Siguiente iteración**: Implementar endpoint de "primer login" que fuerce cambio de contraseña.

#### Notificaciones
- No se implementó sistema de notificaciones por email al crear colaborador o asignar curso.
- En producción se recomienda integrar servicio de email (SendGrid, AWS SES) para enviar credenciales y notificaciones de asignación.

### Detalles Implementación Frontend

Para el frontend se trabajó con Nuxt 3, Vue 3 Composition API y Vuetify 3. Los archivos principales modificados fueron las páginas en `pages/`, componentes reutilizables en `components/`, modelos TypeScript en `models/` y el archivo centralizado de endpoints `endpoints/apiEndpoints.ts`.

#### Arquitectura de Componentes y Modularidad

Se siguió un patrón de componentes smart/dumb donde los componentes de formularios y alertas son genéricos y reutilizables, mientras que las páginas manejan la lógica de negocio y estado. Esta separación permite mantener componentes limpios que solo se preocupan de su presentación y emiten eventos hacia arriba.

1. **Componentes de alertas reutilizables**: Se crearon `components/alerts/SuccessCard.vue` y `components/alerts/ErrorAlert.vue` con props configurables para evitar duplicar código de alertas en cada página. El `SuccessCard` acepta arrays de campos a mostrar y secciones destacadas (como la contraseña temporal), lo que permite usarlo tanto para creación de colaboradores como para asignación de cursos sin modificar el componente.

2. **Componentes de formularios**: Los diálogos `FormsCourseFormDialog.vue`, `FormsCollaboratorFormDialog.vue` y `FormsCourseCollaboratorAssignDialog.vue` se organizaron bajo `components/forms/`. Estos componentes reciben props y emiten eventos (`created`, `assigned`, `error`) sin conocer la lógica de negocio, manteniendo la responsabilidad en las páginas que los consumen.


#### Integración con Backend Optimizado

Un cambio importante fue consumir los nuevos endpoints del backend que ya entregan datos filtrados, evitando traer todos los registros al frontend para filtrarlos ahí.

1. **Endpoint de colaboradores disponibles**: En `FormsCourseCollaboratorAssignDialog.vue` se cambió de usar `endpoints.collaborators()` (que trae TODOS los colaboradores) a `endpoints.courseAvailableCollaborators(courseId)` que solo trae los que NO están inscritos en ese curso. Esto se hizo porque filtrar en el cliente significaba traer datos innecesarios y hacer lógica que el backend puede hacer más eficientemente.

2. **Auto-refresh después de asignación**: Se usó `useAsyncData` con `watch` en las props del curso seleccionado, de modo que cuando se asigna un colaborador exitosamente se llama a `refreshCollaborators()` y la lista se actualiza automáticamente sin recargar la página completa.

3. **Lazy loading de datos**: El modal `AdminEnrolledCollaboratorsDialog.vue` no carga los colaboradores inscritos hasta que se abre el dialog. Esto se hizo con un `watch` sobre el `modelValue` que dispara el fetch solo cuando `isOpen` es true, evitando requests innecesarios.

#### Vista de Cursos del Colaborador e Inscripciones en Administrador

Se desarrolló completamente la página `pages/colaborador/my-courses/index.vue` que antes solo tenía un placeholder "Próximamente".

1. **Cards responsivas**: Se usó un grid de Vuetify con `cols="12" sm="6" md="4"` que adapta de 1 columna en móvil a 3 en desktop. El diseño de las cards muestra toda la info relevante del curso sin saturar (nombre, descripción, duración, versión, estado, fecha de asignación).

2. **Estados visuales**: Los cursos inactivos tienen opacidad reducida (clase `opacity-60`) para indicar visualmente su estado sin ocultar la información. También se muestran dos cards de estadísticas con el total de cursos asignados y la suma de horas.

3. **Empty state**: Cuando el colaborador no tiene cursos se muestra un mensaje amigable con un ícono grande, evitando dejar la vista vacía sin explicación.

4. **Resúmenes**: Se implemento resúmenes al final de estas páginas de forma que se tiene una idea general rápido de los datos.

#### Modelos TypeScript

Se crearon interfaces en `models/` que mapean exactamente a los serializers del backend para mantener type-safety de punta a punta:

- `models/courseCollaboratorList.ts`: Define `EnrolledCollaborator` y `AvailableCollaborator` para las vistas del admin.
- `models/myCourse.ts`: Define `MyCourse` con los campos que retorna el endpoint de colaborador.

Estas interfaces se usan en los parámetros de `$fetch<T>()` para que TypeScript valide que estamos usando los datos correctamente en todo el frontend.

#### Manejo de Estados y UX

En todas las vistas se manejaron consistentemente los estados de loading, error y empty state acorde a lo que ya estaba implementado:

- **Loading**: Progress bar lineal en la parte superior mientras se cargan los datos.
- **Error**: Alert rojo con el mensaje de error, closable por el usuario.
- **Empty state**: Mensajes con iconos grandes y texto explicativo cuando no hay datos.
- **Feedback inmediato**: Los formularios muestran alerts de éxito con la información del registro creado (incluyendo la contraseña temporal en el caso de colaboradores).


### Demostración del Flujo de la Implementación

Para demostrar el flujo de todas las características añadidas se debe hacer los siguiente luego de setear la aplicación:

1. Ingresar con la cuenta de administrador `admin@lifebox.test` pass: `password123`
2. En inicio hacer click en colaboradores
3. Hacer click en el botón + CREAR COLABORADOR, introducir los datos y clickear CREAR
4. Guardar la contraseña generada que se muestra en la pantalla junto al mail y cerrar el aviso
5. Dirigirse a la pestaña de Cursos y hacer click
6. Hacer click en + CREAR CURSO, introducir los datos y clickear en CREAR
7. Una vez creado el curso se muestra en la tabla de cursos, en la columna Acciones aparece un botón de INSCRIBIR, hacer click y seleccionar al colaborador recién creado, dar click a INSCRIBIR
8. Se puede añadir más cursos o colaboradores e inscribirlos
9. Hacer click en la pestaña Inscripciones
10. ahí se debe ver en la tabla el curso recién creado y la persona asignada a ese curso además del resumen disponible
11. Al hacer click en VER DETALLES se muestra una lista de los colaboradores añadidos al curso
12. Hacer click en CERRAR SESIÓN
13. Ingresar con las credenciales creadas
14. Hacer click en IR A MIS CURSOS o MIS CURSOS
15. En esta vista se ve un resumen de los detalles del curso que se ha inscrito recientemente y un resumen de los cursos a los que se inscribió esa persona.

### Palabras Finales

Hay harto espacio para añadir mejoras, creo que es un buen ejercicio para partir, lo disfruté bastante, me hubiera gustado trabajar más en él pero tuve restricciones durante el fin de semana para trabajar, sin embargo considero que le dediqué buena cantidad de tiempo para el resultado y creo que constituye una buena entrega, por lo cual quedo bastante satisfecho, muchas gracias por la oportunidad!
