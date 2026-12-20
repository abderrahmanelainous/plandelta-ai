from alembic import context
from sqlalchemy import create_engine,URL
from backend.store import DATA
engine=create_engine(URL.create('sqlite',database=str(DATA/'plantrace.db')))
with engine.begin() as conn:
    context.configure(connection=conn)
    context.run_migrations()
