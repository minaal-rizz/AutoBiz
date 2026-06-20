from fastapi import APIRouter, HTTPException
from app.database import get_supabase

router = APIRouter(prefix="/users", tags=["Users"])

@router.get("/{user_id}/profile")
async def get_user_profile(user_id: str):
    """
    Fetches the combined user profile and their associated business details.
    """

    print("get_user_profile -> user_id:", user_id)
    supabase = get_supabase()
    if not supabase:
        raise HTTPException(status_code=500, detail="Database connection not configured")
    
    try:
        # Fetch basic user data
        user_resp = supabase.table("users").select("*").eq("id", user_id).execute()
        if not user_resp.data:
            raise HTTPException(status_code=404, detail="User not found")
        user_data = user_resp.data[0]
        
        # Fetch associated business profile
        business_resp = supabase.table("businesses").select("*").eq("user_id", user_id).execute()
        business_data = business_resp.data[0] if business_resp.data else None
        
        return {
            "success": True,
            "user": user_data,
            "business": business_data
        }

    except HTTPException:
        raise
    except Exception as e:
        print("get_user_profile -> error:", repr(e))
        raise HTTPException(status_code=400, detail=str(e))
