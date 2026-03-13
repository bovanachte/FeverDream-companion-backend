from pydantic import BaseModel
from datetime import datetime


class ChildResponse(BaseModel):
    id: int
    name: str
    code: str
    date_of_birth: datetime

    class Config:
        from_attributes = True