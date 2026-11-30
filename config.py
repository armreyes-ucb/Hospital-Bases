import os
from datetime import timedelta, timezone

from dotenv import load_dotenv


load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
MONGO_DATABASE = os.getenv("MONGO_DATABASE", "hospital_db")
HOSPITAL_TIMEZONE = timezone(timedelta(hours=-4), "America/La_Paz")
