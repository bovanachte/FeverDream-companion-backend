from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import List

from infrastructer.database.models import Child as ChildModel, get_db, SessionLocal
from api.schemas.children import ChildResponse

router = APIRouter()


def get_db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/children", response_model=List[ChildResponse])
async def list_children(db: Session = Depends(get_db_session)):
    """List all children"""
    children = db.query(ChildModel).all()
    return children


@router.get("/children/{child_id}", response_model=ChildResponse)
async def get_child(child_id: int, db: Session = Depends(get_db_session)):
    """Get a specific child"""
    child = db.query(ChildModel).filter(ChildModel.id == child_id).first()
    if not child:
        raise HTTPException(status_code=404, detail="Child not found")
    return child