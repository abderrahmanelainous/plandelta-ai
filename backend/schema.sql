CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY,name TEXT NOT NULL,created REAL NOT NULL,demo INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS documents(id TEXT PRIMARY KEY,project TEXT NOT NULL REFERENCES projects(id),role TEXT,name TEXT,hash TEXT,created REAL,UNIQUE(project,role,hash));
CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,project TEXT NOT NULL REFERENCES projects(id),sources TEXT,optin INTEGER DEFAULT 0,status TEXT,stage TEXT,created REAL,lease REAL DEFAULT 0,attempts INTEGER DEFAULT 0,result TEXT,error TEXT);
CREATE TABLE IF NOT EXISTS records(job TEXT REFERENCES jobs(id),kind TEXT,id TEXT,body TEXT,PRIMARY KEY(job,kind,id));
CREATE TABLE IF NOT EXISTS audit(seq INTEGER PRIMARY KEY AUTOINCREMENT,job TEXT REFERENCES jobs(id),target TEXT,decision TEXT,reviewer TEXT,note TEXT,original TEXT,correction TEXT,config TEXT,created REAL);
CREATE INDEX IF NOT EXISTS events_by_job ON audit(job,seq);
PRAGMA user_version=1;
