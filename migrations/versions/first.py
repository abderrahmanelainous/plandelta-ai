from alembic import op
from backend.provider import ROOT
revision='001'
down_revision=None

def upgrade():
    for stmt in (ROOT/'backend/schema.sql').read_text().split(';'):
        if stmt.strip():op.execute(stmt)

def downgrade():
    raise RuntimeError('Use a private backup to restore a previous workspace.')
