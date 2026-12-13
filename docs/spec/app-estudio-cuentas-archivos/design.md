---
type: Design
title: Diseño — cuentas, archivos, derechos de autor y datos personales (app de estudio)
description: Componentes, modelo de datos, interfaces y casos límite que satisfacen los REQ de cuentas, archivos y privacidad.
tags: [diseno, sdd, auth, almacenamiento, datos-personales, app-estudio]
status: draft
generated: { by: claude-code/opus-5.5, at: 2026-12-13T15:26:38Z }
---

# Diseño — cuentas, archivos, derechos de autor y datos personales

Responde a [requirements.md](requirements.md). Nombra categorías, no productos: el stack lo elige
Diego en `stack` (regla 7 de [AGENTS.md](/AGENTS.md)). Los supuestos `S-n` y preguntas `Q-n` están en
los requisitos.

## Resumen de la solución

Cada estudiante tiene un espacio privado. Lo que sube va a un almacenamiento de objetos privado y
cifrado; un pipeline asíncrono lo analiza, extrae el texto y lo trocea para que la IA genere material
de estudio citando la fuente. Toda fila y todo objeto llevan `owner_id`, y la base aplica aislamiento
por fila, de modo que ni un error de la API ni el equipo ven material ajeno. El borrado y la
exportación recorren el mismo inventario de datos.

## Componentes

| Componente | Responsabilidad | REQ |
|---|---|---|
| Identidad (proveedor de auth gestionado o módulo propio) | Registro con verificación, inicio de sesión federado, hash de contraseñas, sesiones, rate limit, recuperación de contraseña, CSRF, segundo factor para operadores | REQ-001, 002, 004, 005, 007, 008 |
| API de cuentas | Perfil, consentimientos, roles, concesiones de soporte | REQ-003, 006, 007, 043 |
| API de archivos | Valida tipo y tamaño, cuota, clasificación y declaración de derechos; emite URLs firmadas | REQ-010, 011, 012, 013, 017, 030, 031 |
| Almacenamiento de objetos privado | Guarda originales cifrados en reposo; clave `owner_id/upload_id`; sin acceso público | REQ-013, 015 |
| Pipeline de ingesta (cola + workers) | Staging → antimalware → extracción aislada de texto/OCR → troceo → embeddings → promoción al almacenamiento definitivo | REQ-011, 014, 016, 018 |
| Base relacional con aislamiento por fila y búsqueda vectorial | Metadatos, texto, fragmentos, material generado, progreso, auditoría | REQ-006, 040, 048 |
| Generador de estudio (su pedagogía va en otra spec; esta fija sus límites de entrada y salida) | Consume solo fragmentos del dueño delimitados como dato, sin herramientas; cita fuente, limita citas textuales, valida la salida con esquema | REQ-032, 035, 036 |
| Pasarela al proveedor de LLM | Único punto de salida a la IA: sin retención ni entrenamiento, sin logs de contenido | REQ-035, 045, 047 |
| Servicio de privacidad (jobs) | Exportación, borrado de cuenta, borrado por inactividad, verificación de borrado | REQ-016, 041, 042, 044 |
| Mesa de avisos de infracción | Formulario público, bloqueo preventivo de original y derivados, contra-aviso, resolución por operador, reincidencia | REQ-033, 034 |
| Logs y auditoría | Logs estructurados sin contenido ni correo; `audit_log` de solo inserción | REQ-045, 048 |
| Runbook de incidentes y política de privacidad | Documentos operativos antes de producción | REQ-046, 047 |

## Datos

Inventario completo de datos personales (REQ-040). Ninguna tabla nueva puede tener datos personales sin
añadirse aquí, a la exportación y al borrado.

```mermaid
erDiagram
  users ||--o{ consents : da
  users ||--o{ uploads : sube
  users ||--o{ support_grants : concede
  users ||--o{ audit_log : genera
  uploads ||--|| upload_texts : "texto extraído"
  uploads ||--o{ chunks : trocea
  chunks ||--o{ study_items : "fuente de"
  users ||--o{ study_items : posee
  study_items ||--o{ reviews : "progreso"
  uploads ||--o{ takedown_notices : "señalado por"

  users { uuid id PK; text email UK; text display_name; bool age_confirmed_16; text country; text role; timestamptz last_active_at; timestamptz deleted_at }
  consents { uuid id PK; uuid owner_id FK; text purpose; text doc_version; bool granted; timestamptz at }
  uploads { uuid id PK; uuid owner_id FK; text object_key; text mime; bigint bytes; text sha256; text kind; text subject; jsonb rights_declaration; text status; timestamptz created_at }
  upload_texts { uuid upload_id PK; uuid owner_id; text content }
  chunks { uuid id PK; uuid owner_id; uuid upload_id FK; int page; text content; vector embedding }
  study_items { uuid id PK; uuid owner_id FK; text type; jsonb body; uuid source_upload_id; uuid source_chunk_id; bool source_deleted; bool blocked }
  reviews { uuid id PK; uuid owner_id; uuid study_item_id FK; int grade; timestamptz at }
  support_grants { uuid id PK; uuid owner_id FK; uuid upload_id; text reason; timestamptz created_at; timestamptz expires_at; timestamptz revoked_at }
  takedown_notices { uuid id PK; uuid upload_id FK; uuid owner_id; text owner_email_hash; text claimant_contact; text status; uuid resolved_by; timestamptz at }
  audit_log { bigint id PK; uuid actor_id; uuid owner_id; text action; timestamptz at }
```

- `uploads.kind` ∈ {`apuntes`, `libro`, `silabo`, `examen`, `otro`}; `status` ∈ {`recibido`,
  `cuarentena`, `procesando`, `listo`, `bloqueado`, `error`}.
- `sha256` solo sirve para deduplicar dentro de la misma cuenta (REQ-015); el índice único es
  `(owner_id, sha256)`.
- Política de aislamiento por fila en todas las tablas con `owner_id`: `owner_id = sesión actual`. El
  rol `operador` se deniega por defecto en todas ellas y en el almacenamiento de objetos; la única vía
  es una función que exige un `support_grants` vigente y no revocado para ese `upload_id` y escribe en
  `audit_log` (REQ-007).
- `source_chunk_id` y `source_upload_id` son claves foráneas con `ON DELETE SET NULL`; al borrar la
  fuente, un job quita las citas textuales de `body` y pone `source_deleted = true` (REQ-016).
- `takedown_notices.upload_id` es nulo si el archivo se borra; el aviso guarda `owner_id` y un hash con
  sal del correo para aplicar la reincidencia tras un borrado de cuenta (REQ-034). `status` ∈
  {`abierto`, `confirmado`, `rechazado`, `sin_contenido`}; lo resuelve un operador (`resolved_by`).
- Al borrar una cuenta, `audit_log.owner_id` y `actor_id` se sustituyen por un seudónimo aleatorio no
  reversible; es la única actualización permitida en esa tabla (REQ-042, REQ-048).
- `takedown_notices.claimant_contact` es dato personal del denunciante: se conserva solo mientras dure
  el caso más el plazo legal (no-verificado), y no se borra con la cuenta denunciada (REQ-042).

### Retención

Plazos asumidos (A), a confirmar con asesoría legal. Cada plazo tiene un job y un test (TASK-023).

| Dato | Plazo | Base |
|---|---|---|
| Cuenta, material, generado y progreso | Mientras la cuenta exista; 24 meses de inactividad (REQ-044) | Ejecución del servicio |
| Exportaciones generadas | 7 días tras generarse | Derecho de acceso (REQ-041) |
| Logs técnicos y datos de sesión (IP, agente) | 90 días | Seguridad |
| `audit_log` | 2 años; seudonimizado si se borra la cuenta | Seguridad y rendición de cuentas |
| Avisos de infracción y hash de correo | 12 meses tras cerrar el caso | Reincidencia (REQ-034) |
| `claimant_contact` | Hasta cerrar el caso + 12 meses (no-verificado) | Defensa ante reclamaciones |
| Copias de respaldo | Rotación de 35 días | Continuidad |

## Interfaces

| Método y ruta | Qué hace | REQ |
|---|---|---|
| `POST /auth/register` · `POST /auth/login` · `POST /auth/logout` | Alta con edad y consentimientos; sesión | 001–005 |
| `POST /auth/password-reset` · `POST /auth/password-reset/confirm` · `PUT /me/email` | Recuperación y cambio con token de un uso; invalida sesiones | 008 |
| `GET/PATCH /me` | Ver y corregir perfil | 043 |
| `PUT /me/consents/{purpose}` | Dar o retirar consentimiento opcional | 003, 043 |
| `POST /uploads` (multipart a la API, que lo deja en staging) | Recibe archivo, `kind`, `subject`, `rights_declaration`; valida tamaño y cuota antes de aceptar | 010–013, 017, 030 |
| `GET /uploads` · `GET /uploads/{id}` | Lista y estado de procesamiento | 006 |
| `GET /uploads/{id}/download` | Emite URL firmada de ≤ 5 min | 013 |
| `DELETE /uploads/{id}` | Borrado en cascada | 016 |
| `POST /me/export` · `GET /me/export/{id}` | Exportación asíncrona | 041 |
| `DELETE /me` | Borrado de cuenta (confirmación doble) | 042 |
| `POST /me/support-grants` · `DELETE /me/support-grants/{id}` | Concede (para un archivo, 72 h) o revoca acceso de soporte | 007 |
| `POST /legal/takedown` (público) · `POST /legal/takedown/{id}/counter` | Aviso y contra-aviso | 033, 034 |

Errores en `application/problem+json` sin detalles internos (estándar de backend de ABM). Recursos de
otra cuenta responden **404**, no 403, para no revelar que existen.

## Casos límite y errores

- Subida directa del navegador al almacenamiento: no se usa en el MVP; si se añade, solo a un área de
  staging con tamaño máximo firmado y promoción tras validar (REQ-011, REQ-014).
- Documento con instrucciones ocultas para la IA → se procesa como texto; la salida que no cumple el
  esquema se descarta y se registra sin contenido (REQ-036).

- Archivo cifrado con contraseña o PDF escaneado sin texto → `error` con mensaje claro, o OCR si la
  imagen es legible (REQ-010).
- Subida interrumpida → el objeto huérfano se limpia en ≤ 24 h; no cuenta para la cuota (REQ-011).
- Positivo de malware → `cuarentena`, se avisa y se borra a los 7 días (REQ-014).
- Borrado de archivo con flashcards ya estudiadas → se conservan las tarjetas y el progreso, con
  `source_deleted = true` y sin cita textual (REQ-016).
- Aviso de infracción sobre material ya borrado → se cierra como "sin contenido" (REQ-033).
- Persona que borra la cuenta con un aviso abierto → se borra igual; se conserva solo el registro del
  aviso (REQ-042).
- Proveedor de LLM caído → la ingesta queda en `procesando` con reintentos; nunca se cambia a otro
  proveedor sin el mismo acuerdo de no retención (REQ-035).
- Notas de medicina con datos de pacientes → aviso en la subida (REQ-017); detección automática de
  datos identificables queda como propuesta futura, no se construye.

## Decisiones registradas

Pendientes de ADR cuando Diego elija el stack:

- Proveedor de identidad gestionado vs. módulo propio (recomendado: gestionado, menos superficie de
  riesgo).
- Proveedor de LLM y su acuerdo de procesamiento de datos sin retención ni entrenamiento (REQ-035).
- Región de la nube y del almacenamiento (afecta la transferencia internacional, REQ-047).

## Trazabilidad

REQ-001 a REQ-008, REQ-010 a REQ-018, REQ-030 a REQ-036 y REQ-040 a REQ-048 aparecen en la tabla de
componentes o de interfaces; [tasks.md](tasks.md) los cubre con tareas y tests.
