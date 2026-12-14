---
type: Tasks
title: Tareas — cuentas, archivos, derechos de autor y datos personales (app de estudio)
description: Matriz TASK ↔ REQ ↔ TEST del módulo de cuentas, archivos y privacidad, agrupada en FU y DU.
tags: [tareas, sdd, trazabilidad, app-estudio]
status: draft
generated: { by: claude-code/opus-5.5, at: 2026-12-13T15:26:38Z }
---

# Tareas — cuentas, archivos, derechos de autor y datos personales

Descompone [design.md](design.md). Los nombres de test son los previstos; el archivo real depende del
stack. Nada se construye hasta que Diego apruebe esta spec (revisión humana obligatoria en SDD).

## Unidades

| Unidad | Tipo | Qué entrega |
|---|---|---|
| FU-01 | Foundation | Esquema, migraciones y aislamiento por fila |
| FU-02 | Foundation | Identidad, sesiones, roles y auditoría |
| DU-01 | Deliverable | Subir, ver, descargar y borrar material |
| DU-02 | Deliverable | Centro de privacidad: consentimientos, exportación, borrado de cuenta |
| DU-03 | Deliverable | Derechos de autor: declaración, avisos y reincidencia |
| DU-04 | Deliverable | Operación: runbook de incidentes, política de privacidad y términos |

## Matriz de trazabilidad

| TASK | Unidad | Descripción | REQ | TEST | Estado |
|---|---|---|---|---|---|
| TASK-001 | FU-01 | Migraciones de las tablas del inventario con `owner_id` e índices | 040 | `test_schema_inventory` | pendiente |
| TASK-002 | FU-01 | Aislamiento por fila, denegación por defecto al operador (tablas y almacenamiento), concesión por archivo y revocable | 006, 007 | `test_rls_other_owner_404`, `test_operator_denied_by_default`, `test_grant_scoped_and_revocable` | pendiente |
| TASK-003 | FU-02 | Registro con verificación, edad mínima y consentimientos versionados | 001, 002, 003 | `test_register_requires_verification`, `test_underage_leaves_no_trace`, `test_consents_versioned` | pendiente |
| TASK-004 | FU-02 | Hash de contraseña, cookies seguras, rate limit por par y global | 004, 005 | `test_password_hash`, `test_cookie_flags`, `test_login_rate_limited`, `test_global_rate_limit` | pendiente |
| TASK-024 | FU-02 | Recuperación y cambio de contraseña y correo, invalidación de sesiones, CSRF, segundo factor de operador | 007, 008 | `test_reset_token_single_use`, `test_sessions_revoked_on_change`, `test_csrf_required`, `test_operator_requires_mfa` | pendiente |
| TASK-005 | FU-02 | `audit_log` de solo inserción, eventos auditados y seudonimización al borrar cuenta | 048, 042 | `test_audit_events`, `test_audit_pseudonymized_on_delete` | pendiente |
| TASK-006 | FU-02 | Logs estructurados sin contenido ni correo | 045 | `test_logs_have_no_content` | pendiente |
| TASK-007 | DU-01 | Subida con validación por contenido, tamaño, cuota, `kind` y materia | 010, 011, 012 | `test_upload_rejects_disguised_exe`, `test_upload_size_and_quota`, `test_upload_requires_kind` | pendiente |
| TASK-008 | DU-01 | Almacenamiento privado cifrado y URL firmada de descarga | 013, 015 | `test_signed_url_expires`, `test_no_cross_account_dedup` | pendiente |
| TASK-009 | DU-01 | Pipeline: staging → antimalware → extracción aislada → troceo → embeddings → promoción | 011, 014, 018 | `test_eicar_quarantined`, `test_pipeline_happy_path`, `test_extractor_resource_limits` | pendiente |
| TASK-010 | DU-01 | Borrado de archivo en cascada, citas quitadas y marca en lo generado | 016 | `test_delete_upload_cascades`, `test_generated_quotes_stripped` | pendiente |
| TASK-011 | DU-01 | Lista cerrada `health_subjects` y aviso de datos de pacientes | 017 | E2E `upload_health_warning` | pendiente |
| TASK-012 | DU-02 | Corregir perfil y retirar consentimientos opcionales | 043 | `test_withdraw_optional_consent` | pendiente |
| TASK-013 | DU-02 | Exportación asíncrona (originales + JSON) | 041 | `test_export_covers_inventory` | pendiente |
| TASK-014 | DU-02 | Borrado de cuenta, job de verificación y rotación de respaldos | 042 | `test_account_deletion_leaves_nothing` | pendiente |
| TASK-015 | DU-02 | Borrado por inactividad con aviso previo | 044 | `test_inactive_account_flow` | pendiente |
| TASK-016 | DU-03 | Declaración de acceso legítimo en libros y exámenes | 030 | `test_rights_declaration_required` | pendiente |
| TASK-017 | DU-03 | Allowlist de rutas sin compartir ni publicar material | 031 | `test_routes_match_allowlist` | pendiente |
| TASK-018 | DU-03 | Citas con fuente y límite de 50 palabras textuales | 032 | eval `eval_verbatim_limit` | pendiente |
| TASK-019 | DU-03 | Formulario de aviso, bloqueo de original y derivados, contra-aviso, resolución y reincidencia | 033, 034 | `test_takedown_flow`, `test_takedown_blocks_derived`, `test_repeat_infringer_suspended`, `test_reregistration_blocked` | pendiente |
| TASK-020 | DU-03 | Pasarela LLM única con proveedor sin retención; ADR del acuerdo | 035, 047 | revisión humana + `test_llm_gateway_is_only_egress` | pendiente |
| TASK-025 | DU-03 | Contenido subido delimitado como dato, generador sin herramientas, salida validada por esquema | 036 | eval `eval_prompt_injection_docs` | pendiente |
| TASK-021 | DU-04 | Runbook de incidentes (48 h) y plantillas de aviso | 046 | revisión humana | pendiente |
| TASK-022 | DU-04 | Política de privacidad y términos (con transferencias internacionales) | 047, 003 | revisión humana + abogado | pendiente |
| TASK-023 | DU-02 | Jobs de retención según la tabla de [design.md](design.md#retención) | 040, 041, 042 | `test_retention_jobs` | pendiente |

## Verificación de cobertura antes de cerrar

- [x] Todo `REQ-NNN` de [requirements.md](requirements.md) aparece en al menos una fila.
- [ ] Toda fila tiene un `TEST` ejecutable (falta elegir stack).
- [x] Revisión humana de Diego sobre requisitos y supuestos S-1 a S-6 (2026-12-14).
