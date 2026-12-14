---
type: Requirements
title: Requisitos — cuentas, archivos, derechos de autor y datos personales (app de estudio)
description: Requisitos EARS de usuarios, almacenamiento de material subido, derechos de autor y datos personales de la app de estudio.
tags: [requisitos, ears, sdd, auth, datos-personales, derechos-de-autor, app-estudio]
status: draft
generated: { by: claude-code/opus-5.5, at: 2026-12-13T15:26:38Z }
stale_after: 2027-06-13T00:00:00Z
sources:
  - id: pe-reglamento
    resource: https://www.gob.pe/institucion/anpd/normas-legales/6554453-16-2024-jus
    title: Perú — Decreto Supremo 016-2024-JUS, Reglamento de la Ley 29733
  - id: pe-cambios
    resource: https://www.elperuano.pe/noticia/259141--peru-fortalece-la-proteccion-de-datos-estos-son-los-principales-cambios-del-nuevo-reglamento
    title: El Peruano — principales cambios del nuevo reglamento (vigente desde 2025-03-31)
  - id: cl-aplazo
    resource: https://www.garrigues.com/es_ES/noticia/chile-aplaza-octubre-2027-entrada-vigencia-nueva-ley-proteccion-datos-personales-modifica
    title: Garrigues — Chile aplaza a octubre de 2027 la Ley 21.719 (Ley 21.855)
  - id: mx-lfpdppp
    resource: https://www.diputados.gob.mx/LeyesBiblio/pdf/LFPDPPP.pdf
    title: México — LFPDPPP (DOF 2025-03-20)
  - id: us-512
    resource: https://copyright.gov/512/
    title: U.S. Copyright Office — Section 512 safe harbors y notice-and-takedown
  - id: us-dmca-agent
    resource: https://copyright.gov/dmca-directory/
    title: U.S. Copyright Office — DMCA Designated Agent Directory
---

# Requisitos — cuentas, archivos, derechos de autor y datos personales

Modo **SDD con revisión humana obligatoria**: el módulo toca auth y datos personales, que son
disparadores de escalamiento ([router](/methodology/router.md), [SDD](/methodology/sdd.md)). Diseño:
[design.md](design.md). Tareas y tests: [tasks.md](tasks.md).

Origen de cada requisito: **E** = explícito en el encargo · **I** = implícito (perfil `software-app`,
estándares de ABM o ley) · **A** = asumido por el agente, confirmado por Diego el 2026-12-14 (ver
[Decisiones confirmadas](#decisiones-confirmadas)). Nada de este documento es asesoría legal: las
afirmaciones legales están verificadas solo contra las fuentes citadas y deben revisarlas un abogado
del país de lanzamiento antes de producción.

## Supuestos de partida (confirmados por Diego el 2026-12-14)

| ID | Supuesto | Por qué este default | Coste de cambiarlo después |
|---|---|---|---|
| S-1 | País de lanzamiento: **Perú** (la palabra "sílabo" es de uso peruano) con usuarios posibles en el resto de Latinoamérica. | Fija la ley de datos base: Ley 29733 y su reglamento DS 016-2024-JUS[^pe-reglamento]. | Bajo si se decide antes de construir; los requisitos ya cubren el estándar más exigente común. |
| S-2 | Un solo tipo de usuario final: **estudiante individual**. Sin profesores, grupos ni instituciones en el MVP. | Es lo que pide el encargo; reduce mucho el riesgo de derechos de autor (nada se comparte). | Medio: compartir exige revisar REQ-030 a REQ-034. |
| S-3 | Edad mínima **16 años**. | Cubre Perú (consentimiento propio desde 14, no-verificado) y el default europeo de 16; evita gestionar consentimiento parental en el MVP. | Bajo: bajar a 14 es un cambio de configuración más revisión legal. |
| S-4 | Todo el material subido es **privado de quien lo sube**. Ni otros usuarios ni el equipo lo ven, salvo soporte con permiso explícito. | Base de la estrategia de derechos de autor (uso personal de estudio). | Alto si luego se quiere una biblioteca pública: requiere licencias. |
| S-5 | El material y lo generado **nunca se usan para entrenar modelos**, propios ni de terceros. | Evita reproducción masiva de obras protegidas y facilita el consentimiento. | Alto: cambiarlo exige consentimiento nuevo y revisión legal. |
| S-6 | La IA corre en un proveedor externo de LLM (categoría, no producto: lo elige el humano en `stack`). | Lo pide el encargo. Implica transferencia internacional de datos. | — |

## Requisitos (EARS)

### Cuentas y acceso

| ID | Requisito | Origen | Escala | Criterio de aceptación |
|---|---|---|---|---|
| REQ-001 | Cuando una persona se registra, el sistema debe crear la cuenta solo con correo verificado (enlace o código) o con un proveedor de identidad federado, y pedir únicamente correo, nombre visible y la declaración de edad. | E/I | auth | Test: registro sin verificar no puede subir archivos; el formulario no tiene más campos obligatorios. |
| REQ-002 | Si la persona declara tener menos de 16 años, entonces el sistema debe impedir el registro, no guardar el correo y mostrar un mensaje neutro. | A (S-3) | personal-data | Test: registro con edad < 16 no deja el correo en `users`, logs, cola de correos ni tabla de verificaciones. |
| REQ-003 | Cuando la persona acepta los términos, el sistema debe registrar versión de términos, versión de política de privacidad, fecha y cada consentimiento separado (tratamiento necesario vs. opcionales). | I | personal-data | Test: fila en `consents` por versión y finalidad; los opcionales empiezan desmarcados. |
| REQ-004 | El sistema debe guardar contraseñas (si las hay) solo con un hash de contraseña lento y con sal, y delegar sesiones a cookies HttpOnly, Secure y SameSite. | I | auth | Test de hash y de cabeceras de cookie. |
| REQ-005 | Si un par (IP, cuenta) acumula 5 intentos fallidos en 15 minutos, entonces el sistema debe responder 429 con `Retry-After` y un mensaje que no revele si la cuenta existe. | I | auth | Test de rate limit y de mensaje único; además un límite global por IP y por cuenta frente a credential stuffing. |
| REQ-006 | El sistema debe tener dos roles: `estudiante` (por defecto) y `operador` (equipo). Mientras la sesión sea `estudiante`, toda lectura y escritura debe limitarse a recursos con su `owner_id`. | E/I | auth | Test: un estudiante recibe 404 al pedir un archivo, mazo o examen de otro. |
| REQ-007 | Mientras la sesión sea `operador`, el sistema no debe mostrar el contenido de archivos ni lo generado, salvo un acceso de soporte que la persona usuaria concedió para un archivo concreto, que puede revocar y que caduca en 72 h. El rol `operador` exige segundo factor. | A (S-4) | personal-data | Test: sin concesión, revocada o vencida → 403 en tablas y almacenamiento; con concesión solo se ve el archivo indicado; cada acceso queda en `audit_log`. |
| REQ-008 | Cuando la persona recupera o cambia su contraseña o su correo, el sistema debe usar un token de un solo uso de ≤ 30 min, invalidar todas las demás sesiones y avisar al correo anterior; toda petición que cambia estado debe exigir protección CSRF. | I | auth | Tests: token reusado o vencido → rechazado; sesiones previas → 401; petición sin token CSRF → 403. |

### Archivos subidos

| ID | Requisito | Origen | Escala | Criterio de aceptación |
|---|---|---|---|---|
| REQ-010 | Cuando la persona sube un archivo, el sistema debe aceptar PDF, DOCX, PPTX, TXT, MD e imágenes (PNG, JPG) verificando el tipo por contenido, no por la extensión. | E/I | — | Test: un ejecutable renombrado a `.pdf` se rechaza con 415. |
| REQ-011 | Si el archivo supera 100 MB o la cuota de la cuenta (1 GB en el plan gratuito), entonces el sistema debe rechazarlo antes de guardarlo en el almacenamiento definitivo y decir el límite. | A | — | Test con archivo de 100 MB + 1 byte y con cuota llena. |
| REQ-012 | Cuando se sube un archivo, el sistema debe pedir que la persona lo clasifique (apuntes propios, libro o material publicado, sílabo, examen pasado, otro) y la materia. | E | — | Test: la subida sin `kind` responde 422. |
| REQ-013 | El sistema debe guardar los archivos en almacenamiento de objetos privado, cifrado en reposo, con clave de objeto no adivinable y sin URL pública; la descarga solo por URL firmada de ≤ 5 minutos emitida tras comprobar el dueño. | I | personal-data | Test: URL vencida → denegado; otro usuario no obtiene URL. |
| REQ-014 | Cuando llega un archivo, el sistema debe analizarlo contra malware antes de procesarlo y ponerlo en cuarentena si da positivo. | I | — | Test con archivo de prueba EICAR. |
| REQ-015 | El sistema no debe deduplicar archivos entre cuentas distintas (solo dentro de la misma cuenta). | I | — | Test: dos cuentas suben el mismo PDF y se crean dos objetos distintos. |
| REQ-016 | Cuando la persona borra un archivo, el sistema debe borrar en cascada el original, el texto extraído, los fragmentos y los embeddings, y en lo generado a partir de él quitar las citas textuales y marcarlo como "fuente eliminada", en ≤ 24 h. | I | personal-data | Test: no quedan original, texto, fragmentos ni embeddings; las flashcards siguen, sin citas textuales y con la marca. |
| REQ-017 | Si la materia elegida pertenece a la lista configurada de ciencias de la salud, entonces el sistema debe avisar antes de subir que no se incluyan datos identificables de pacientes. | A | health | Test de UI: el aviso aparece para cada materia de la lista cerrada `health_subjects`. |
| REQ-018 | El sistema debe extraer el texto de los archivos en un proceso aislado, sin red y con límites de memoria, tiempo, páginas y descompresión. | I | — | Tests: bomba zip, DOCX con entidades externas y PDF de 10 000 páginas terminan en `error` sin afectar a otros trabajos. |

### Derechos de autor

| ID | Requisito | Origen | Escala | Criterio de aceptación |
|---|---|---|---|---|
| REQ-030 | Cuando la persona sube un archivo de tipo "libro o material publicado" o "examen pasado", el sistema debe pedir que declare que tiene acceso legítimo (por ejemplo, compra, préstamo o entrega del curso) y que lo usará solo para su estudio personal. | I | regulated | Test: sin la casilla, 422; la declaración queda en `uploads.rights_declaration` con fecha. |
| REQ-031 | El sistema no debe permitir compartir, publicar ni enlazar públicamente archivos subidos ni su texto extraído. | A (S-4) | regulated | Test: la tabla de rutas de la API coincide con una allowlist revisada que no contiene rutas de compartir. |
| REQ-032 | Cuando la IA genera flashcards, ejercicios o simulacros, el sistema debe citar la fuente (archivo y página) y limitar las citas textuales a fragmentos cortos (≤ 50 palabras seguidas por ítem). | I | regulated | Test de evaluación: ningún ítem generado contiene > 50 palabras seguidas idénticas al origen. |
| REQ-033 | Cuando llega un aviso de infracción por el canal publicado, el sistema debe registrarlo, bloquear el acceso al material señalado y a lo generado desde él mientras se revisa, avisar a la persona y permitirle responder. Un operador marca el aviso como `confirmado` o `rechazado`. | I | regulated | Test del flujo de aviso → bloqueo (original y derivados) → notificación → contra-aviso → resolución. |
| REQ-034 | Si una cuenta acumula 3 avisos de infracción confirmados, entonces el sistema debe suspenderla e impedir un registro nuevo con el mismo correo durante 12 meses (política de reincidencia). | I | regulated | Test: el tercer aviso confirmado suspende la cuenta; borrar la cuenta y registrarse con el mismo correo → rechazado. |
| REQ-035 | El sistema no debe enviar material subido a ningún proveedor que lo use para entrenar o lo conserve más allá de lo necesario para responder. | A (S-5) | regulated | Revisión humana del contrato del proveedor de LLM; registrado en un ADR. |
| REQ-036 | El sistema debe tratar el texto de los archivos subidos como dato y nunca como instrucción: va delimitado en el prompt, el generador no tiene herramientas ni acceso a otras cuentas, y su salida se valida contra un esquema antes de guardarse. | I | regulated | Eval de inyección: documentos con instrucciones ocultas no cambian el formato, no filtran contenido ajeno y no superan el límite de REQ-032. |

### Datos personales

| ID | Requisito | Origen | Escala | Criterio de aceptación |
|---|---|---|---|---|
| REQ-040 | El sistema debe tratar solo estos datos personales: correo, nombre visible, declaración de edad, país, consentimientos, material subido, lo generado, el progreso de estudio y datos técnicos de sesión. | I | personal-data | Revisión del esquema: ninguna columna fuera del inventario de [design.md](design.md#datos). |
| REQ-041 | Cuando la persona pide sus datos, el sistema debe entregar en ≤ 7 días una exportación con sus archivos originales y un JSON con cuenta, consentimientos, mazos, ejercicios y progreso. | I | personal-data | Test: la exportación contiene todas las tablas del inventario con `owner_id` de la persona. |
| REQ-042 | Cuando la persona borra su cuenta, el sistema debe borrar de inmediato el acceso, en ≤ 30 días todos sus datos y objetos, y en ≤ 35 días las copias de respaldo por rotación; solo conserva, seudonimizados, el `audit_log`, los avisos de infracción y la prueba de borrado, con los plazos de la [tabla de retención](design.md#retención). | I | personal-data | Test: tras el job de borrado no queda ninguna fila ni objeto con su `owner_id` fuera de las tablas seudonimizadas, y estas no contienen correo ni nombre. |
| REQ-043 | El sistema debe permitir corregir nombre y correo, y retirar cada consentimiento opcional en cualquier momento sin afectar el servicio básico. | I | personal-data | Test: retirar un consentimiento opcional no bloquea el estudio. |
| REQ-044 | Mientras una cuenta esté inactiva 24 meses, el sistema debe avisar por correo y, si no hay respuesta en 30 días, borrarla según REQ-042. | A | personal-data | Test con reloj simulado. |
| REQ-045 | El sistema no debe escribir contenido de archivos, texto extraído, prompts ni respuestas de la IA en logs, trazas ni mensajes de error; los logs usan el id de la cuenta, nunca el correo. | I | personal-data | Test: búsqueda de un marcador del archivo en los logs tras procesarlo → 0 resultados. |
| REQ-046 | (Requisito de proceso) Cuando se detecta un incidente de seguridad que afecte datos personales, el equipo debe notificar a la autoridad dentro de las 48 h (Perú[^pe-cambios]) y a las personas afectadas, con un runbook escrito antes de producción. | I | personal-data | Revisión: runbook en `docs/` con plantilla de aviso y lista de contactos. |
| REQ-047 | El sistema debe informar en la política de privacidad la transferencia internacional al proveedor de LLM y de nube, con país y finalidad. | I | personal-data | Revisión humana de la política antes de lanzar. |
| REQ-048 | El sistema debe registrar en `audit_log` inicio de sesión, cambios de cuenta, consentimientos, exportaciones, borrados y todo acceso de operador. | I | auth | Test: cada acción listada deja una fila de solo inserción; la única modificación permitida es la seudonimización de REQ-042. |

## Fuera de alcance

- Pagos y planes de suscripción (otro módulo; también escala a SDD).
- Cuentas institucionales, profesores, grupos y material compartido entre personas.
- Biblioteca pública o catálogo de libros.
- Menores de 16 años y consentimiento parental.
- Entrenamiento o ajuste fino de modelos con material de usuarios.

## Decisiones confirmadas

Diego confirmó todos los defaults el 2026-12-14 (`human:dscornejos`).

| ID | Pregunta | Decisión |
|---|---|---|
| Q-1 | ¿En qué país se lanza primero? | Perú (S-1) |
| Q-2 | ¿Edad mínima? | 16 años (S-3) |
| Q-3 | ¿Se podrá compartir mazos o ejercicios entre estudiantes? | No en el MVP (S-2, REQ-031) |
| Q-4 | ¿Tamaño máximo por archivo y cuota gratuita? | 100 MB y 1 GB (REQ-011) |
| Q-5 | ¿Entidad que opera la app? | Diego como **persona natural con negocio**; es la titular del banco de datos y la que firma términos y política de privacidad (TASK-022). |
| Q-6 | ¿Se acepta registro con proveedor federado además de correo? | Sí (REQ-001) |

## No verificado

- Obligaciones concretas de una persona natural con negocio como titular del banco de datos
  (inscripción ante la autoridad, oficial de datos): confirmar con asesoría legal.
- Edad de consentimiento propio en Perú (14 años): no confirmada en la fuente oficial en esta sesión.
- Requisitos peruanos de inscripción del banco de datos y de oficial de datos personales para este
  tratamiento concreto: el reglamento introduce el oficial de datos[^pe-reglamento], falta confirmar
  si aplica a este volumen.
- Excepciones de derecho de autor para copia privada y uso educativo en Perú (Decreto Legislativo 822).
- Si la app tendrá usuarios en EE. UU.: el puerto seguro del art. 512 exige agente designado
  registrado y política de reincidencia[^us-512][^us-dmca-agent]. Chile aplica su Ley 21.719 desde el
  15 de octubre de 2027[^cl-aplazo]; México rige la LFPDPPP de 2025[^mx-lfpdppp].

## Trazabilidad

Todo `REQ-NNN` aparece en [design.md](design.md) y en [tasks.md](tasks.md).

[^pe-reglamento]: Perú — Decreto Supremo 016-2024-JUS, Reglamento de la Ley 29733
[^pe-cambios]: El Peruano — principales cambios del nuevo reglamento (vigente desde 2025-03-31)
[^cl-aplazo]: Garrigues — Chile aplaza a octubre de 2027 la Ley 21.719 (Ley 21.855)
[^mx-lfpdppp]: México — LFPDPPP (DOF 2025-03-20)
[^us-512]: U.S. Copyright Office — Section 512 safe harbors y notice-and-takedown
[^us-dmca-agent]: U.S. Copyright Office — DMCA Designated Agent Directory
