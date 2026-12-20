"""Delete a single generated demo only when its ID and explicit confirmation are supplied."""
import argparse
from backend import store as s

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--id')
    parser.add_argument('--confirm',action='store_true')
    args=parser.parse_args()
    s.migrate()
    with s.db() as db:
        if not args.id or not args.confirm:
            for row in db.execute('SELECT id,name FROM projects WHERE demo=1'):print(*row)
            return
        db.execute('BEGIN IMMEDIATE')
        key=args.id
        s.one(db,'SELECT id FROM projects WHERE id=? AND demo=1',key)
        docs=s.many(db,'SELECT id,hash,role FROM documents WHERE project=?',key)
        from scripts.fixtures import bundle
        from backend.extraction import digest
        files,_=bundle()
        if len(docs)!=4 or any(d['hash']!=digest(files[d['role']]) for d in docs):raise SystemExit('Demo sources changed. Refusing reset.')
        if db.execute("SELECT 1 FROM jobs WHERE project=? AND status IN ('running','queued')",(key,)).fetchone():raise SystemExit('Wait for processing.')
        for table in ('audit','records'):
            db.execute('DELETE FROM '+table+' WHERE job IN (SELECT id FROM jobs WHERE project=?)',(key,))
        db.execute('DELETE FROM jobs WHERE project=?',(key,))
        db.execute('DELETE FROM documents WHERE project=?',(key,))
        db.execute('DELETE FROM projects WHERE id=?',(key,))
    for d in docs:
        path=(s.DATA/d['id']).resolve()
        if path.parent==s.DATA and path.is_file() and digest(path.read_bytes())==d['hash']:path.unlink()

if __name__=='__main__':main()
