import os
from typing import Optional

from dotenv import load_dotenv
from supabase import create_client, Client


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
env_path = os.path.join(BASE_DIR, ".env")

load_dotenv(dotenv_path=env_path, override=True)


def get_supabase() -> Optional[Client]:
    supabase_url = os.getenv("SUPABASE_URL")
    supabase_key = os.getenv("SUPABASE_KEY")

    if not supabase_url:
        print("get_supabase -> SUPABASE_URL missing")
        return None

    if not supabase_key:
        print("get_supabase -> SUPABASE_KEY missing")
        return None

    try:
        client = create_client(supabase_url, supabase_key)
        print("get_supabase -> Supabase client created successfully")
        return client

    except Exception as e:
        print("get_supabase -> Error creating client:", repr(e))
        return None