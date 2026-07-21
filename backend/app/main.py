"""FastAPI application factory and default application instance."""

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.router import api_router
from backend.app.core.config import Settings, get_settings
from backend.app.core.errors import (
    formula_generation_error_handler,
    formula_parser_error_handler,
    request_validation_error_handler,
    unexpected_error_handler,
)
from backend.app.core.middleware import RequestIDMiddleware
from backend.app.services.formula_analysis.analyzer import FormulaAnalyzer
from backend.app.services.formula_debugging.debugger import FormulaDebugger
from backend.app.services.formula_explanation.explainer import FormulaExplainer
from backend.app.services.formula_generation.errors import FormulaGenerationError
from backend.app.services.formula_generation.generator import FormulaGenerator
from backend.app.services.formula_optimization.optimizer import FormulaOptimizer
from backend.app.services.formula_parser.errors import FormulaParserError
from backend.app.services.formula_parser.service import FormulaParserService


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build an application using an explicitly validated settings object."""
    resolved_settings = settings or get_settings()
    application = FastAPI(
        title=resolved_settings.app_name,
        version=resolved_settings.app_version,
        docs_url="/docs" if resolved_settings.app_env != "production" else None,
        redoc_url=None,
    )
    application.state.settings = resolved_settings
    application.state.formula_parser = FormulaParserService()
    application.state.formula_analyzer = FormulaAnalyzer()
    application.state.formula_explainer = FormulaExplainer()
    application.state.formula_debugger = FormulaDebugger(
        application.state.formula_parser, application.state.formula_analyzer
    )
    application.state.formula_generator = FormulaGenerator(
        application.state.formula_parser,
        application.state.formula_analyzer,
        application.state.formula_explainer,
    )
    application.state.formula_optimizer = FormulaOptimizer(application.state.formula_parser)
    application.add_middleware(RequestIDMiddleware)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(resolved_settings.frontend_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "X-Request-ID"],
    )
    application.add_exception_handler(RequestValidationError, request_validation_error_handler)
    application.add_exception_handler(FormulaParserError, formula_parser_error_handler)
    application.add_exception_handler(FormulaGenerationError, formula_generation_error_handler)
    application.add_exception_handler(Exception, unexpected_error_handler)
    application.include_router(api_router)
    return application


app = create_app()
