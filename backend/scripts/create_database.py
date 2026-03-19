"""Create the database if it doesn't exist"""

import sys
from pathlib import Path

# Add parent directory to path to import app modules
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError, ProgrammingError
from app.config import settings


def create_database():
    """Create the database if it doesn't exist"""
    
    # Parse the database URL to get database name and connection without database
    db_url = settings.database_url
    
    # Extract database name from URL
    # Format: postgresql://user:pass@host:port/dbname
    parts = db_url.rsplit('/', 1)
    if len(parts) != 2:
        print(f"❌ Invalid DATABASE_URL format: {db_url}")
        sys.exit(1)
    
    base_url = parts[0]
    db_name = parts[1].split('?')[0]  # Remove query parameters if any
    
    print(f"Database name: {db_name}")
    print(f"Connecting to: {base_url}/postgres")
    
    # Connect to default 'postgres' database to create our database
    postgres_url = f"{base_url}/postgres"
    
    try:
        # Create engine for postgres database
        engine = create_engine(postgres_url, isolation_level="AUTOCOMMIT")
        
        with engine.connect() as conn:
            # Check if database exists
            result = conn.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :dbname"),
                {"dbname": db_name}
            )
            exists = result.scalar() is not None
            
            if exists:
                print(f"✅ Database '{db_name}' already exists")
            else:
                # Create database
                print(f"Creating database '{db_name}'...")
                conn.execute(text(f'CREATE DATABASE "{db_name}"'))
                print(f"✅ Database '{db_name}' created successfully!")
        
        engine.dispose()
        
        # Test connection to the new database
        print(f"\nTesting connection to '{db_name}'...")
        test_engine = create_engine(db_url)
        with test_engine.connect() as conn:
            result = conn.execute(text("SELECT version()"))
            version = result.scalar()
            print(f"✅ Connected successfully!")
            print(f"PostgreSQL version: {version[:50]}...")
        
        test_engine.dispose()
        
        print(f"\n🎉 You can now run: alembic upgrade head")
        
    except OperationalError as e:
        print(f"❌ Connection error: {e}")
        print("\nPossible issues:")
        print("1. PostgreSQL is not running")
        print("2. Incorrect username/password in DATABASE_URL")
        print("3. PostgreSQL is not accepting connections on localhost:5432")
        print("\nCheck your .env file and PostgreSQL configuration.")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    create_database()
