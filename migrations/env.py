from alembic import context
from sqlalchemy import create_engine,URL
from backend.store import database_path
engine=create_engine(URL.create('sqlite',database=str(database_path())))
with engine.begin() as conn:
    context.configure(connection=conn)
    context.run_migrations()
