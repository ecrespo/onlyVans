import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()

@dataclass
class Env:
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")

env = Env()