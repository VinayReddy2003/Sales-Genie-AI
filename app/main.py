from app.response_metrics import ResponseMetrics, ResponseTimeMiddleware
from app.routers import analytics

from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends
from app.auth import router as auth_router, require_user, local_hubspot_disabled, signing_key
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse
from app.api.hubspot_routes import router as hubspot_router
from app.config import get_settings
from app.access_management import router as access_router
from app.google_auth import router as google_router
from app.routers import leads, intelligence, outreach, scoring, crm, module5

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Run database migrations separately before startup.
    signing_key()
    app.state.response_metrics.reset()
    yield


def create_app():
    settings = get_settings()

    # Disable default Swagger UI to create our own.
    app = FastAPI(
        title=settings.app_name,
        version="1.1.0",
        description="",
        docs_url=None,
        lifespan=lifespan
    )

    # CORS configuration
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            x.strip() for x in settings.cors_origins.split(",")
        ],
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["*"]
    )

    # Modules 1–5
    app.include_router(leads.router, dependencies=[Depends(require_user)])
    app.include_router(intelligence.router, dependencies=[Depends(require_user)])
    app.include_router(outreach.router, dependencies=[Depends(require_user)])
    app.include_router(scoring.router, dependencies=[Depends(require_user)])
    app.include_router(crm.router, dependencies=[Depends(require_user)])
    app.state.response_metrics = ResponseMetrics()
    app.add_middleware(ResponseTimeMiddleware, metrics=app.state.response_metrics)
    app.include_router(analytics.router, dependencies=[Depends(require_user)])
    app.include_router(module5.router, dependencies=[Depends(require_user)])
    app.include_router(hubspot_router, dependencies=[Depends(local_hubspot_disabled)])
    app.include_router(auth_router)
    app.include_router(access_router)
    app.include_router(google_router)

    # Health endpoint
    @app.get("/health", tags=["System"])
    def health():
        return {
            "status": "ok",
            "application": settings.app_name,
            "active_modules": 5,
            "integrations": ["crm"]
        }

    # Custom Swagger UI
    @app.get("/docs", include_in_schema=False)
    def custom_swagger():
        html = get_swagger_ui_html(
            openapi_url=app.openapi_url,
            title="SalesGenie AI - API Documentation"
        ).body.decode("utf-8")

        # Hide the OpenAPI JSON link in the Swagger UI
        html = html.replace(
            "</head>",
            """
            <style>
                .swagger-ui .info .url {
                    display: none !important;
                }

                .swagger-ui .info a[href$="/openapi.json"] {
                    display: none !important;
                }
            </style>
            </head>
            """
        )

        return HTMLResponse(content=html)

    return app


app = create_app()
