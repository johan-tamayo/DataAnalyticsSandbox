"""Initialize database with tables and sample data"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path to import app modules
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import text
from app.db.database import engine, async_engine
from app.db.base import Base
from app.config import settings

# Import all models to register them
from app.models import (
    Project,
    Session,
    Message,
    UploadedFile,
    CodeExecution,
    Artifact,
    Version,
    SharedExperiment,
)


def create_tables():
    """Create all tables in the database (sync version)"""
    print(f"Creating tables in database: {settings.database_url}")
    
    try:
        # Test connection
        with engine.connect() as conn:
            result = conn.execute(text("SELECT version()"))
            version = result.scalar()
            print(f"Connected to PostgreSQL: {version}")
        
        # Create all tables
        Base.metadata.create_all(bind=engine)
        print("✅ All tables created successfully!")
        
        # List created tables
        with engine.connect() as conn:
            result = conn.execute(text(
                "SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename"
            ))
            tables = [row[0] for row in result]
            print(f"\nCreated {len(tables)} tables:")
            for table in tables:
                print(f"  - {table}")
                
    except Exception as e:
        print(f"❌ Error creating tables: {e}")
        sys.exit(1)


def drop_tables():
    """Drop all tables in the database (sync version)"""
    print(f"Dropping all tables in database: {settings.database_url}")
    
    response = input("Are you sure you want to drop ALL tables? (yes/no): ")
    if response.lower() != "yes":
        print("Aborted.")
        return
    
    try:
        Base.metadata.drop_all(bind=engine)
        print("✅ All tables dropped successfully!")
    except Exception as e:
        print(f"❌ Error dropping tables: {e}")
        sys.exit(1)


async def create_sample_data():
    """Create sample data for testing"""
    from app.db.database import AsyncSessionLocal
    from app.models import Project, Session, Message
    from app.models.message import MessageRole
    
    print("Creating sample data...")
    
    async with AsyncSessionLocal() as db:
        try:
            # Create a sample project
            project = Project(
                name="Sample Project",
                description="A sample data analysis project"
            )
            db.add(project)
            await db.flush()
            
            # Create a sample session
            session = Session(
                project_id=project.id,
                name="Sample Session",
                description="Initial data exploration"
            )
            db.add(session)
            await db.flush()
            
            # Create sample messages
            messages = [
                Message(
                    session_id=session.id,
                    role=MessageRole.USER,
                    content="Load the data and show me the first few rows"
                ),
                Message(
                    session_id=session.id,
                    role=MessageRole.ASSISTANT,
                    content="I'll load the data and display the first rows for you."
                ),
            ]
            db.add_all(messages)
            
            await db.commit()
            print("✅ Sample data created successfully!")
            print(f"\n  Project ID: {project.id}")
            print(f"  Session ID: {session.id}")
            print(f"  Messages: {len(messages)}")
            
        except Exception as e:
            await db.rollback()
            print(f"❌ Error creating sample data: {e}")
            sys.exit(1)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Database initialization utilities")
    parser.add_argument(
        "command",
        choices=["create", "drop", "reset", "sample"],
        help="Command to execute: create (create tables), drop (drop tables), reset (drop + create), sample (add sample data)"
    )
    
    args = parser.parse_args()
    
    if args.command == "create":
        create_tables()
    elif args.command == "drop":
        drop_tables()
    elif args.command == "reset":
        drop_tables()
        create_tables()
    elif args.command == "sample":
        create_tables()
        asyncio.run(create_sample_data())
