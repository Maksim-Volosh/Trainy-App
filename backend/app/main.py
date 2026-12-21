from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.routers import (
    admin,
    exercise_images,
    exercises,
    imports,
    limits,
    me,
    plan,
    preferences,
    programs,
    progress,
    shares,
    start_path,
    today,
    weights,
    workouts,
)
from app.core.config import Settings
from app.core.container import Container
from app.domain.exceptions import (
    AccessDeniedError,
    BodyWeightNotFoundError,
    ConsentNotCompleteError,
    DuplicateExerciseNameError,
    EmptyFeedbackError,
    ExerciseInUseError,
    ExerciseNotFoundError,
    FeedbackTooLongError,
    ImportNotFoundError,
    IncompleteMappingError,
    InvalidImportFileError,
    InvalidInitDataError,
    LimitNotFoundError,
    ProgramNotFoundError,
    ProgramTooLongError,
    WorkoutNotFoundError,
)

_ERROR_STATUSES: dict[type[Exception], int] = {
    InvalidInitDataError: 401,
    AccessDeniedError: 403,
    EmptyFeedbackError: 422,
    ConsentNotCompleteError: 422,
    BodyWeightNotFoundError: 404,
    FeedbackTooLongError: 422,
    ExerciseNotFoundError: 404,
    DuplicateExerciseNameError: 409,
    ExerciseInUseError: 409,
    ImportNotFoundError: 404,
    ProgramNotFoundError: 404,
    ProgramTooLongError: 409,
    WorkoutNotFoundError: 404,
    LimitNotFoundError: 404,
    IncompleteMappingError: 422,
    InvalidImportFileError: 422,
}


async def _handle_domain_error(_: Request, error: Exception) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=_ERROR_STATUSES[type(error)])


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.container = Container(Settings())
    yield
    await app.state.container.close()


def create_app() -> FastAPI:
    app = FastAPI(
        title="Trainy API",
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    for error_type in _ERROR_STATUSES:
        app.add_exception_handler(error_type, _handle_domain_error)
    app.include_router(me.router, prefix="/api")
    app.include_router(start_path.router, prefix="/api")
    app.include_router(weights.router, prefix="/api")
    app.include_router(admin.router, prefix="/api")
    app.include_router(exercises.router, prefix="/api")
    app.include_router(exercise_images.router, prefix="/api")
    app.include_router(imports.router, prefix="/api")
    app.include_router(plan.router, prefix="/api")
    app.include_router(programs.router, prefix="/api")
    app.include_router(programs.templates_router, prefix="/api")
    app.include_router(workouts.router, prefix="/api")
    app.include_router(today.router, prefix="/api")
    app.include_router(preferences.router, prefix="/api")
    app.include_router(limits.router, prefix="/api")
    app.include_router(progress.router, prefix="/api")
    app.include_router(shares.router, prefix="/api")

    @app.get("/api/health", include_in_schema=False)
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
