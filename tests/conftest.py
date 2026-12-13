import os

# Safe test-only defaults so pytest can run without a developer .env file.
os.environ.setdefault("APP_SECRET", "test-only-secret-not-for-deployment")
os.environ.setdefault("STAFF_API_KEY", "test-only-staff-key-not-for-deployment")
os.environ.setdefault("DATABASE_URL", "sqlite:///./data/retail.db")
os.environ.setdefault("REDIS_URL", "")
os.environ.setdefault("MONGODB_URL", "")
