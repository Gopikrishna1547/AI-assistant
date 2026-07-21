"""Root API router."""

from fastapi import APIRouter

from backend.app.api.v1.formula_analysis import router as formula_analysis_router
from backend.app.api.v1.formula_debugging import router as formula_debugging_router
from backend.app.api.v1.formula_explanation import router as formula_explanation_router
from backend.app.api.v1.formula_generation import router as formula_generation_router
from backend.app.api.v1.formula_optimization import router as formula_optimization_router
from backend.app.api.v1.formulas import router as formulas_router
from backend.app.api.v1.health import router as health_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health_router)
api_router.include_router(formulas_router)
api_router.include_router(formula_analysis_router)
api_router.include_router(formula_explanation_router)
api_router.include_router(formula_debugging_router)
api_router.include_router(formula_generation_router)
api_router.include_router(formula_optimization_router)
