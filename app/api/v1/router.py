from fastapi import APIRouter, Depends

from app.api.security import require_admin_for_protected_routes
from app.api.v1.routers import (
    additional_training_router,
    certification_router,
    contact_info_router,
    contact_messages_router,
    cv_router,
    education_router,
    health_router,
    language_router,
    profile_router,
    programming_language_router,
    projects_router,
    skill_router,
    social_networks_router,
    tools_router,
    work_experience_router,
)

# Router principal de la versión 1 de la API.
# La dependencia de seguridad se aplica a TODAS las rutas: exige la clave de
# administrador en escrituras y recursos privados (ver app/api/security.py).
api_v1_router = APIRouter(
    dependencies=[Depends(require_admin_for_protected_routes)],
)

# ===== SISTEMA =====
api_v1_router.include_router(health_router.router)

# ===== INFORMACIÓN PERSONAL =====
api_v1_router.include_router(profile_router.router)
api_v1_router.include_router(contact_info_router.router)
api_v1_router.include_router(social_networks_router.router)

# ===== EXPERIENCIA PROFESIONAL =====
api_v1_router.include_router(work_experience_router.router)
api_v1_router.include_router(projects_router.router)

# ===== HABILIDADES =====
api_v1_router.include_router(skill_router.router)
api_v1_router.include_router(tools_router.router)
api_v1_router.include_router(programming_language_router.router)

# ===== IDIOMAS =====
api_v1_router.include_router(language_router.router)

# ===== FORMACIÓN =====
api_v1_router.include_router(education_router.router)
api_v1_router.include_router(additional_training_router.router)
api_v1_router.include_router(certification_router.router)

# ===== CONTACTO =====
api_v1_router.include_router(contact_messages_router.router)

# ===== CV COMPLETO =====
api_v1_router.include_router(cv_router.router)
