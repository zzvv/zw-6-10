from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import os
import uuid
from app.core.database import get_db
from app.core.config import settings
from app.dependencies import get_current_user, require_role
from app.models import User, WorkerProfile, Order, WorkerSchedule, ServicePhoto
from app.schemas import WorkerProfileOut, OrderOut, ScheduleOut, ScheduleBase, ServicePhotoOut

router = APIRouter(prefix="/worker", tags=["Worker"])

@router.get("/profile", response_model=WorkerProfileOut)
def get_profile(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    profile = db.query(WorkerProfile).filter(WorkerProfile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile

@router.put("/profile", response_model=WorkerProfileOut)
def update_profile(data: dict, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    profile = db.query(WorkerProfile).filter(WorkerProfile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    for k, v in data.items():
        if hasattr(profile, k):
            setattr(profile, k, v)
    db.commit()
    db.refresh(profile)
    return profile

@router.get("/orders", response_model=List[OrderOut])
def worker_orders(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Order).filter(Order.worker_id == current_user.id).order_by(Order.created_at.desc()).all()

@router.post("/orders/{order_id}/accept", response_model=OrderOut)
def accept_order(order_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_role("worker"))):
    order = db.query(Order).filter(Order.id == order_id, Order.worker_id == current_user.id, Order.status == "assigned").first()
    if not order:
        raise HTTPException(status_code=400, detail="Order not available")
    order.status = "accepted"
    db.commit()
    db.refresh(order)
    return order

@router.post("/orders/{order_id}/start", response_model=OrderOut)
def start_service(order_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_role("worker"))):
    order = db.query(Order).filter(Order.id == order_id, Order.worker_id == current_user.id, Order.status == "accepted").first()
    if not order:
        raise HTTPException(status_code=400, detail="Order not available")
    order.status = "in_service"
    db.commit()
    db.refresh(order)
    return order

@router.post("/orders/{order_id}/complete", response_model=OrderOut)
def complete_service(order_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_role("worker"))):
    order = db.query(Order).filter(Order.id == order_id, Order.worker_id == current_user.id, Order.status == "in_service").first()
    if not order:
        raise HTTPException(status_code=400, detail="Order not available")
    order.status = "completed"
    db.commit()
    db.refresh(order)
    return order

@router.get("/schedules", response_model=List[ScheduleOut])
def get_schedules(db: Session = Depends(get_db), current_user: User = Depends(require_role("worker"))):
    return db.query(WorkerSchedule).filter(WorkerSchedule.worker_id == current_user.id).order_by(WorkerSchedule.work_date).all()

@router.post("/schedules", response_model=ScheduleOut)
def add_schedule(data: ScheduleBase, db: Session = Depends(get_db), current_user: User = Depends(require_role("worker"))):
    s = WorkerSchedule(worker_id=current_user.id, work_date=data.work_date, start_time=data.start_time, end_time=data.end_time, is_available=data.is_available)
    db.add(s)
    db.commit()
    db.refresh(s)
    return s

@router.put("/schedules/{sid}", response_model=ScheduleOut)
def update_schedule(sid: int, data: ScheduleBase, db: Session = Depends(get_db), current_user: User = Depends(require_role("worker"))):
    s = db.query(WorkerSchedule).filter(WorkerSchedule.id == sid, WorkerSchedule.worker_id == current_user.id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Schedule not found")
    s.work_date = data.work_date
    s.start_time = data.start_time
    s.end_time = data.end_time
    s.is_available = data.is_available
    db.commit()
    db.refresh(s)
    return s

@router.post("/orders/{order_id}/photos", response_model=ServicePhotoOut)
def upload_service_photo(
    order_id: int,
    photo_type: str = Form(..., description="before 或 after"),
    description: Optional[str] = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("worker"))
):
    if photo_type not in ["before", "after"]:
        raise HTTPException(status_code=400, detail="photo_type 必须是 before 或 after")
    order = db.query(Order).filter(Order.id == order_id, Order.worker_id == current_user.id).first()
    if not order:
        raise HTTPException(status_code=404, detail="订单不存在或您无权操作此订单")
    if photo_type == "before" and order.status not in ["accepted", "in_service"]:
        raise HTTPException(status_code=400, detail="当前订单状态不允许上传服务前照片")
    if photo_type == "after" and order.status not in ["in_service", "completed"]:
        raise HTTPException(status_code=400, detail="当前订单状态不允许上传服务后照片")
    ext = file.filename.split(".")[-1].lower() if "." in file.filename else ""
    if ext not in settings.ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"不支持的文件格式，仅允许: {', '.join(settings.ALLOWED_IMAGE_EXTENSIONS)}")
    sub_dir = os.path.join(settings.UPLOAD_DIR, "service_photos", str(order_id))
    os.makedirs(sub_dir, exist_ok=True)
    unique_name = f"{photo_type}_{uuid.uuid4().hex}.{ext}"
    file_path = os.path.join(sub_dir, unique_name)
    content = file.file.read()
    if len(content) > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(status_code=400, detail="文件大小超过限制（最大 10MB）")
    with open(file_path, "wb") as f:
        f.write(content)
    relative_path = f"uploads/service_photos/{order_id}/{unique_name}"
    photo = ServicePhoto(
        order_id=order_id,
        worker_id=current_user.id,
        photo_type=photo_type,
        file_path=relative_path,
        file_name=file.filename,
        description=description
    )
    db.add(photo)
    db.commit()
    db.refresh(photo)
    return photo

@router.get("/orders/{order_id}/photos", response_model=List[ServicePhotoOut])
def get_order_photos(order_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_role("worker"))):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="订单不存在")
    if current_user.role == "worker" and order.worker_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权查看此订单的照片")
    return db.query(ServicePhoto).filter(ServicePhoto.order_id == order_id).order_by(ServicePhoto.created_at.asc()).all()
