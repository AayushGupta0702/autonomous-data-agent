from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import init_db
from app.routes import uploads, chat

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize the SQLite tables on startup
    init_db()
    yield
    # Shutdown logic (none needed currently)

app = FastAPI(
    title="Autonomous Data Agent API",
    description="Backend service for querying and visualizing data using DuckDB and Gemini.",
    version="1.0.0",
    lifespan=lifespan
)

# Set up CORS middleware so Next.js frontend can connect
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify the exact frontend domain (e.g., http://localhost:3000)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(uploads.router)
app.include_router(chat.router)

@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "autonomous-data-agent-backend"}
