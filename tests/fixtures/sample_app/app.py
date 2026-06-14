"""Sample Python module referencing env vars — used by tests."""
import os

db = os.environ["DATABASE_URL"]
secret = os.getenv("SECRET_KEY")
debug = os.environ.get("DEBUG", "0")        # intentional: not in .env.example (UNUSED? actually used)
api_key = os.environ["STRIPE_API_KEY"]      # UNDECLARED — no STRIPE_API_KEY in .env.example
