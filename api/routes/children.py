from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import List

from infrastructure.models import Child
from infrastructure.database import get_db
from api.schemas import ChildResponse

router = APIRouter(prefix="/children", tags=["children"])


@router.get("/", response_model=List[ChildResponse])
async def list_children(db: Session = Depends(get_db)):
    return db.query(Child).all()


@router.get("/{child_id}", response_model=ChildResponse)
async def get_child(child_id: int, db: Session = Depends(get_db)):
    child = db.query(Child).filter(Child.id == child_id).first()
    if not child:
        raise HTTPException(status_code=404, detail="Child not found")
    return child