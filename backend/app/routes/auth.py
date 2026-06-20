from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from app.schemas.models import UserCreate, UserLogin, BusinessCreate
from app.database import get_supabase

router = APIRouter(prefix="/auth", tags=["Authentication"])

# SignUp
from fastapi import APIRouter, HTTPException
from app.database import get_supabase
from app.schemas.models import UserCreate, UserLogin
from app.utils.security import hash_password, verify_password
import uuid


router = APIRouter(
    prefix="/auth",
    tags=["Auth"]
)


# SignUp
@router.post("/signup")
async def signup(user: UserCreate):

    supabase = get_supabase()

    if not supabase:
        raise HTTPException(
            status_code=500,
            detail="Database connection not configured"
        )

    try:
        # Check if email already exists
        existing_user = (
            supabase
            .table("users")
            .select("id,email")
            .eq("email", user.email)
            .execute()
        )

        if existing_user.data:
            raise HTTPException(
                status_code=400,
                detail="User with this email already exists"
            )

        hashed_password = hash_password(user.password)

        
        # Insert user into public.users
        response = (
            supabase
            .table("users")
            .insert({
                "id": str(uuid.uuid4()),
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "password_hash": hashed_password
            })
            .execute()
        )

        created_user = response.data[0] if response.data else None

        if created_user:
            created_user.pop("password_hash", None)

        return {
            "message": "User created successfully",
            "user": created_user
        }

    except HTTPException:
        raise

    except Exception as e:
        print("signup -> error:", repr(e))
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )
# @router.post("/signup")
# async def signup(user: UserCreate):
#     supabase = get_supabase()
#     if not supabase:
#         raise HTTPException(status_code=500, detail="Database connection not configured")
    
#     try:
#         # Register user with Supabase Auth
#         response = supabase.auth.sign_up({
#             "email": user.email,
#             "password": user.password,
#             "options": {
#                 "data": {
#                     "first_name": user.first_name,
#                     "last_name": user.last_name
#                 }
#             }
#         })
#         return {"message": "User created successfully. Please check your email to verify.", "user": response.user}
#     except Exception as e:
#         raise HTTPException(status_code=400, detail=str(e))


# Login
@router.post("/login")
async def login(user: UserLogin):

    supabase = get_supabase()

    if not supabase:
        raise HTTPException(
            status_code=500,
            detail="Database connection not configured"
        )

    try:
        # Get user from public.users table
        response = (
            supabase
            .table("users")
            .select("*")
            .eq("email", user.email)
            .execute()
        )

        if not response.data:
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password"
            )

        db_user = response.data[0]

        # Check password hash
        stored_password_hash = db_user.get("password_hash")

        if not stored_password_hash:
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password"
            )

        is_password_valid = verify_password(
            user.password,
            stored_password_hash
        )

        if not is_password_valid:
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password"
            )

        # Never return password_hash to frontend
        db_user.pop("password_hash", None)

        return {
            "message": "Login successful",
            "user": db_user
        }

    except HTTPException:
        raise

    except Exception as e:
        print("login -> error:", repr(e))
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

@router.post("/onboard_business")
async def onboard_business(business: BusinessCreate):
    supabase = get_supabase()
    if not supabase:
        raise HTTPException(status_code=500, detail="Database connection not configured")
    
    try:
        # Insert business details into the businesses table
        data, count = supabase.table("businesses").insert({
            "user_id": business.user_id,
            "company_name": business.company_name,
            "industry_type": business.industry_type,
            "company_size": business.company_size,
            "role": business.role,
            "goals": business.goals
        }).execute()
        return {"message": "Business profile created successfully", "data": data}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/check_business/{user_id}")
async def check_business(user_id: str):
    supabase = get_supabase()
    if not supabase:
        raise HTTPException(status_code=500, detail="Database connection not configured")
    
    try:
        response = supabase.table("businesses").select("id").eq("user_id", user_id).execute()
        return {"has_business": len(response.data) > 0}
    except Exception as e:
        print("check_business -> error:", repr(e))
        raise HTTPException(status_code=400, detail=str(e))
