from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import get_settings
from app.routers import pantry, auth, meal_concepts, recipes, shopping
from datetime import datetime
from app.database import Base, engine


# --- 2. Create all database tables on startup ---
# This looks at your app/models/ and creates tables.
Base.metadata.create_all(bind=engine)
# ------------------------------------------------

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description="Athyra Meal Planning API - Two-Phase Meal Generation System",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS - Allow frontend to access backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# Include routers
app.include_router(auth.router, prefix="/api")
app.include_router(pantry.router, prefix="/api")
app.include_router(meal_concepts.router, prefix="/api")  # Phase 1: Concept generation
app.include_router(recipes.router, prefix="/api")  # Phase 2: Detailed recipes
app.include_router(shopping.router, prefix="/api")  # Phase 2: Shopping lists


# Health check
@app.get("/health")
async def health_check():
    return {
        "status": "ok",
        "timestamp": datetime.utcnow().isoformat()
    }

# Root
@app.get("/")
async def root():
    return {
        "message": "Athyra API",
        "docs": "/docs",
        "health": "/health"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)