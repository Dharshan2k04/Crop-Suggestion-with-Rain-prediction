# Load environment variables from a local .env file (if present) as soon as
# the app package is imported, so every module can read os.getenv(...).
from dotenv import load_dotenv

load_dotenv()
