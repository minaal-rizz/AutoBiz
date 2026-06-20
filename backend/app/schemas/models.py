from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List

class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6)
    first_name: str
    last_name: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=72)
    
class BusinessCreate(BaseModel):
    user_id: str
    company_name: str
    industry_type: str
    company_size: str
    role: str
    goals: List[str]

class WorkflowCreate(BaseModel):
    business_id: str
    workflow_name: str
    description: Optional[str] = None
    is_active: bool = True

class SessionResponse(BaseModel):
    session_id: str
    user_id: str
    turn_count: int = 0
    last_intent: Optional[str] = None
    exists: bool = True
