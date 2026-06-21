import os
from dotenv import load_dotenv

load_dotenv() # Load environment variables from .env file

class Config:
    SECRET_KEY = os.getenv('SECRET_KEY') # This line should have 4 spaces before it
    # Ensure BASE_DIR points to the root of your project (CollegeAttendanceSystem folder)
    BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')) # This line should also have 4 spaces
    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(BASE_DIR, 'site.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Twilio Credentials
    TWILIO_ACCOUNT_SID = os.getenv('TWILIO_ACCOUNT_SID')
    TWILIO_AUTH_TOKEN = os.getenv('TWILIO_AUTH_TOKEN')
    TWILIO_PHONE_NUMBER = os.getenv('TWILIO_PHONE_NUMBER')

    # Paths for face recognition data
    FACE_ENCODINGS_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'face_encodings.pkl')
    DATASET_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'dataset')

    # SMS time (adjust for your college's schedule, e.g., 12 PM IST)
    SMS_SEND_HOUR = 12
    SMS_SEND_MINUTE = 0
    TIMEZONE = 'Asia/Kolkata' # Your timezone (important for accurate SMS timing)

    # Verified numbers for Twilio trial (IMPORTANT: Remove in production or use Twilio's API to manage)
    VERIFIED_NUMBERS = [
        "+91 8294692605", # Added comma here, lists need commas
        "+91 9 142922247",
        "+91 9 039585789",
        "+91 9 934997579",
        "+91 6 299986612",
        "+91 8 1 15564772"
    ]