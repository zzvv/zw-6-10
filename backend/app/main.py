import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'deps'))
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.core.database import engine, Base
from app.core.config import settings
from app.routers import auth, service, order, worker, admin

Base.metadata.create_all(bind=engine)

os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
photos_dir = os.path.join(settings.UPLOAD_DIR, "service_photos")
os.makedirs(photos_dir, exist_ok=True)

app = FastAPI(title="Housekeeping Service Platform")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

app.include_router(auth.router)
app.include_router(service.router)
app.include_router(order.router)
app.include_router(worker.router)
app.include_router(admin.router)

@app.get("/health")
def health():
    return {"status": "ok"}
