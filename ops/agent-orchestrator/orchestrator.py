#!/usr/bin/env python3
"""Small, dependency-free local control plane for reviewed DUO coding tasks."""
from __future__ import annotations
import argparse, fcntl, hmac, ipaddress, json, os, queue, secrets, shutil, signal, sqlite3, subprocess, threading, time, uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STATE = Path(os.environ.get('DUO_ORCH_STATE', HERE / 'state'))
DB = STATE / 'orchestrator.sqlite3'
TOKEN_FILE = STATE / 'access.token'
ROLES = {'architect', 'backend', 'frontend', 'qa', 'security', 'ai_product'}
MAX_BODY = 64 * 1024

def now(): return datetime.now(timezone.utc).isoformat()
def summarize_codex_event(line):
    try: event=json.loads(line)
    except (ValueError,TypeError): return None
    kind=event.get('type','event'); item=event.get('item') or {}; item_type=item.get('type','')
    if kind=='thread.started': return 'Codex создал рабочую сессию'
    if kind=='turn.started': return 'Codex начал выполнение задачи'
    if kind=='turn.completed': return 'Codex завершил ход и готовит итог'
    if kind=='item.started': return {'command_execution':'Запускает команду проверки','file_change':'Готовит изменение файла','agent_message':'Формирует отчёт','reasoning':'Анализирует задачу'}.get(item_type,'Начал этап: '+(item_type or 'unknown'))
    if kind=='item.completed': return {'command_execution':'Завершил команду проверки','file_change':'Завершил изменение файла','agent_message':'Добавил сообщение в отчёт','reasoning':'Завершил этап анализа'}.get(item_type,'Завершил этап: '+(item_type or 'unknown'))
    if kind=='error': return 'Codex сообщил об ошибке'
    if kind=='turn.failed': return 'Выполнение Codex завершилось с ошибкой'
    return None
def safe_text(value, limit): return isinstance(value, str) and 0 < len(value.strip()) <= limit
def validate_bind_host(host):
    try: address=ipaddress.ip_address(host)
    except ValueError as exc: raise ValueError('DUO Orchestrator is local-only; bind host must be 127.0.0.1 or ::1') from exc
    if not address.is_loopback: raise ValueError('DUO Orchestrator is local-only; non-loopback bind addresses are forbidden')
    return str(address)
def terminate_process_group(proc, grace=3):
    try: os.killpg(proc.pid,signal.SIGTERM)
    except ProcessLookupError: pass
    try: proc.wait(timeout=grace)
    except subprocess.TimeoutExpired: pass
    try: os.killpg(proc.pid,signal.SIGKILL)
    except ProcessLookupError: pass
    try: return proc.wait(timeout=3)
    except subprocess.TimeoutExpired:
        proc.kill(); return proc.wait(timeout=2)
def build_codex_command(codex, role, prompt, model=None):
    sandbox='read-only' if role in {'architect','qa','security'} else 'workspace-write'
    selected_model=model or os.environ.get('DUO_CODEX_MODEL','gpt-6-luna')
    return [codex,'--model',selected_model,'--config','approval_policy=\"never\"','--config','model_reasoning_effort=\"medium\"','exec','--json','--sandbox',sandbox,'--trust',prompt]

class Store:
    def __init__(self, path=DB):
        self.path = Path(path); self.path.parent.mkdir(parents=True, exist_ok=True); self.path.parent.chmod(0o700)
        with self.connection() as db:
            db.executescript('''
            CREATE TABLE IF NOT EXISTS tasks (
              id TEXT PRIMARY KEY, title TEXT NOT NULL, prompt TEXT NOT NULL, role TEXT NOT NULL,
              priority INTEGER NOT NULL DEFAULT 50, status TEXT NOT NULL,
              created_at TEXT NOT NULL, updated_at TEXT NOT NULL, approved_at TEXT,
              started_at TEXT, finished_at TEXT, branch TEXT, worktree TEXT,
              exit_code INTEGER, result TEXT, error TEXT
            );
            CREATE TABLE IF NOT EXISTS events (
              seq INTEGER PRIMARY KEY AUTOINCREMENT, task_id TEXT, at TEXT NOT NULL,
              kind TEXT NOT NULL, message TEXT NOT NULL, data TEXT NOT NULL DEFAULT '{}'
            );
            CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            INSERT OR IGNORE INTO meta(key,value) VALUES ('paused','1');
            ''')
        self.path.chmod(0o600)
    def connect(self):
        db=sqlite3.connect(self.path, timeout=10); db.row_factory=sqlite3.Row
        db.execute('PRAGMA journal_mode=WAL'); db.execute('PRAGMA foreign_keys=ON'); return db
    @contextmanager
    def connection(self):
        db=self.connect()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
    def event(self, db, task_id, kind, message, data=None):
        db.execute('INSERT INTO events(task_id,at,kind,message,data) VALUES(?,?,?,?,?)', (task_id,now(),kind,message,json.dumps(data or {},ensure_ascii=False)))
    def create(self, title, prompt, role, priority=50):
        task_id=str(uuid.uuid4()); stamp=now()
        with self.connection() as db:
            db.execute('INSERT INTO tasks(id,title,prompt,role,priority,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?)',(task_id,title.strip(),prompt.strip(),role,priority,'awaiting_approval',stamp,stamp))
            self.event(db,task_id,'created','Задача создана и ожидает подтверждения',{'role':role,'priority':priority})
        return self.get(task_id)
    def get(self, task_id):
        with self.connection() as db:
            row=db.execute('SELECT * FROM tasks WHERE id=?',(task_id,)).fetchone()
            return dict(row) if row else None
    def tasks(self, limit=100):
        with self.connection() as db: return [dict(r) for r in db.execute('SELECT * FROM tasks ORDER BY created_at DESC LIMIT ?', (limit,))]
    def approve(self, task_id):
        with self.connection() as db:
            cur=db.execute("UPDATE tasks SET status='queued',approved_at=?,updated_at=? WHERE id=? AND status='awaiting_approval'",(now(),now(),task_id))
            if cur.rowcount: self.event(db,task_id,'approved','Задача подтверждена владельцем и добавлена в очередь')
        return self.get(task_id)
    def control(self, paused):
        with self.connection() as db:
            db.execute("INSERT INTO meta(key,value) VALUES('paused',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",('1' if paused else '0',))
            self.event(db,None,'control','Очередь приостановлена' if paused else 'Очередь возобновлена')
    def is_paused(self):
        with self.connection() as db:
            row=db.execute("SELECT value FROM meta WHERE key='paused'").fetchone(); return not row or row['value']=='1'
    def claim(self):
        with self.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            paused=db.execute("SELECT value FROM meta WHERE key='paused'").fetchone()
            if not paused or paused['value']=='1': return None
            row=db.execute("SELECT * FROM tasks WHERE status='queued' ORDER BY priority DESC,created_at LIMIT 1").fetchone()
            if not row: return None
            stamp=now(); db.execute("UPDATE tasks SET status='running',started_at=?,updated_at=? WHERE id=?",(stamp,stamp,row['id']))
            self.event(db,row['id'],'started','Worker забрал задачу в работу')
            result=dict(row); result.update(status='running',started_at=stamp,updated_at=stamp); return result
    def progress(self, task_id, message, data=None):
        with self.connection() as db: self.event(db,task_id,'agent_progress',message,data)
    def recover_stale_running(self):
        with self.connection() as db:
            rows=db.execute("SELECT id FROM tasks WHERE status='running'").fetchall()
            for row in rows:
                message='Worker перезапущен во время задачи; проверьте worktree и trace, затем при необходимости создайте новую задачу'
                db.execute("UPDATE tasks SET status='failed',finished_at=?,updated_at=?,error=? WHERE id=?",(now(),now(),message,row['id']))
                self.event(db,row['id'],'recovered',message)
    def finish(self, task_id, exit_code, result, error=None, branch=None, worktree=None):
        status='completed' if exit_code==0 else 'failed'
        with self.connection() as db:
            db.execute('UPDATE tasks SET status=?,finished_at=?,updated_at=?,exit_code=?,result=?,error=?,branch=?,worktree=? WHERE id=?',(status,now(),now(),exit_code,result[-12000:] if result else None,error[-4000:] if error else None,branch,worktree,task_id))
            self.event(db,task_id,status,'Codex завершил задачу' if exit_code==0 else 'Codex завершился с ошибкой',{'exit_code':exit_code,'branch':branch,'worktree':worktree})
    def events(self, after=0, limit=200):
        with self.connection() as db:
            return [dict(r) for r in db.execute('SELECT * FROM events WHERE seq>? ORDER BY seq LIMIT ?', (after,limit))]
    def status(self):
        with self.connection() as db:
            counts={r['status']:r['n'] for r in db.execute('SELECT status,COUNT(*) n FROM tasks GROUP BY status')}
            active=db.execute("SELECT id,title,role,started_at FROM tasks WHERE status='running' ORDER BY started_at DESC LIMIT 1").fetchone()
        worker_pid=None; worker_running=False; lock_path=STATE/'worker.lock'
        if lock_path.exists():
            fd=os.open(lock_path,os.O_RDWR)
            try:
                try: fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
                except BlockingIOError: worker_running=True
                else: fcntl.flock(fd,fcntl.LOCK_UN)
            finally: os.close(fd)
        if worker_running:
            try: worker_pid=int((STATE/'worker.pid').read_text().strip())
            except (OSError,ValueError): worker_pid=None
        return {'paused':self.is_paused(),'counts':counts,'active':dict(active) if active else None,'codex_available':bool(shutil.which(os.environ.get('DUO_CODEX_BIN','codex'))),'codex_model':os.environ.get('DUO_CODEX_MODEL','gpt-6-luna'),'worker_running':worker_running,'worker_pid':worker_pid if worker_running else None,'repo':str(ROOT)}

class Worker:
    def __init__(self, store, once=False): self.store=store; self.once=once; self.stop=threading.Event()
    def run(self):
        STATE.mkdir(parents=True,exist_ok=True); STATE.chmod(0o700)
        lock_path=STATE/'worker.lock'; lock_fd=os.open(lock_path,os.O_CREAT|os.O_RDWR,0o600)
        try: fcntl.flock(lock_fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            os.close(lock_fd); raise RuntimeError('A DUO worker is already running')
        os.ftruncate(lock_fd,0); os.write(lock_fd,str(os.getpid()).encode()); os.fsync(lock_fd)
        (STATE/'worker.pid').write_text(str(os.getpid())); (STATE/'worker.pid').chmod(0o600)
        self.store.recover_stale_running()
        print('DUO worker online; paused=',self.store.is_paused(),flush=True)
        try:
            while not self.stop.is_set():
                task=self.store.claim()
                if task:
                    self.execute(task)
                    if self.once: return
                else:
                    if self.once: return
                    self.stop.wait(2)
        finally:
            try: (STATE/'worker.pid').unlink()
            except FileNotFoundError: pass
            fcntl.flock(lock_fd,fcntl.LOCK_UN); os.close(lock_fd)
    def execute(self, task):
        binary=os.environ.get('DUO_CODEX_BIN','codex'); codex=shutil.which(binary)
        if not codex:
            self.store.finish(task['id'],127,'',f"Codex CLI не найден: {binary}. Установите Codex CLI и выполните вход; задача оставлена в истории.")
            return
        branch='agent/orch-'+task['id'][:8]
        worktree=Path(os.environ.get('DUO_ORCH_WORKTREES',STATE/'worktrees'))/task['id']
        worktree.parent.mkdir(parents=True,exist_ok=True)
        try:
            subprocess.run(['git','worktree','add','-b',branch,str(worktree),'HEAD'],cwd=ROOT,check=True,capture_output=True,text=True,timeout=60)
            role_file=ROOT/'.codex'/'agents'/f"{task['role']}.toml"
            role_text=role_file.read_text(encoding='utf-8') if role_file.exists() else ''
            prompt=(f"DUO repository instructions: read AGENTS.md and relevant project docs first.\n"
                    f"Assigned role: {task['role']}\nRole profile:\n{role_text}\n\n"
                    f"Task: {task['title']}\n\n{task['prompt']}\n\n"
                    "Safety: work only in this worktree; do not commit, push, open PRs, merge, deploy, access Primary Supabase DB, alter secrets, or run production writes. Run focused tests. Report exact changed files, commands, results, and blockers. Stop after this bounded task.")
            timeout=int(os.environ.get('DUO_AGENT_TIMEOUT_SECONDS','1800'))
            command=build_codex_command(codex,task['role'],prompt)
            log_dir=STATE/'runs'; log_dir.mkdir(parents=True,exist_ok=True); log_dir.chmod(0o700)
            log_path=log_dir/f"{task['id']}.jsonl"
            proc=subprocess.Popen(command,cwd=worktree,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',bufsize=1,start_new_session=True)
            lines=queue.Queue()
            def pump_output():
                try:
                    for line in proc.stdout: lines.put(line)
                finally: lines.put(None)
            reader=threading.Thread(target=pump_output,daemon=True); reader.start()
            output_tail=''; timed_out=False; stream_done=False; deadline=time.monotonic()+timeout
            with log_path.open('w',encoding='utf-8') as log:
                log_path.chmod(0o600)
                while not stream_done:
                    remaining=deadline-time.monotonic()
                    if remaining<=0:
                        timed_out=True; terminate_process_group(proc,grace=2); reader.join(timeout=3)
                        if reader.is_alive():
                            try: proc.stdout.close()
                            except OSError: pass
                            lines.put(None); reader.join(timeout=1)
                        while not lines.empty():
                            pending=lines.get_nowait()
                            if pending is None: break
                            log.write(pending); log.flush(); output_tail=(output_tail+pending)[-12000:]
                            summary=summarize_codex_event(pending)
                            if summary: self.store.progress(task['id'],summary,{'log_file':str(log_path)})
                        stream_done=True; break
                    try: line=lines.get(timeout=max(0.1,min(1.0,remaining)))
                    except queue.Empty: continue
                    if line is None: stream_done=True; continue
                    log.write(line); log.flush(); output_tail=(output_tail+line)[-12000:]
                    summary=summarize_codex_event(line)
                    if summary: self.store.progress(task['id'],summary,{'log_file':str(log_path)})
            reader.join(timeout=2); exit_code=proc.wait()
            if timed_out: exit_code=124
            error='Превышен лимит времени' if timed_out else (None if exit_code==0 else f'Codex exit code {exit_code}')
            self.store.finish(task['id'],exit_code,output_tail,error,branch,str(worktree))
        except Exception as exc:
            self.store.finish(task['id'],1,'',repr(exc),branch,str(worktree))

class Handler(BaseHTTPRequestHandler):
    store=None; token=''
    def log_message(self, fmt, *args): print('%s - %s'%(self.address_string(),fmt%args),flush=True)
    def send_json(self, code, payload):
        raw=json.dumps(payload,ensure_ascii=False).encode(); self.send_response(code); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Content-Length',str(len(raw))); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(raw)
    def authorized(self):
        supplied=self.headers.get('Authorization','').removeprefix('Bearer ').strip()
        return bool(self.token) and hmac.compare_digest(supplied,self.token)
    def body(self):
        size=int(self.headers.get('Content-Length','0'))
        if size<1 or size>MAX_BODY: raise ValueError('invalid body size')
        data=json.loads(self.rfile.read(size))
        if not isinstance(data,dict): raise ValueError('JSON body must be an object')
        return data
    def do_HEAD(self):
        path=urlparse(self.path).path
        if path=='/' or path=='/api/health':
            self.send_response(200); self.send_header('Content-Length','0'); self.end_headers(); return
        self.send_response(404); self.end_headers()
    def do_GET(self):
        path=urlparse(self.path).path
        if path=='/api/health': return self.send_json(200,{'ok':True,'service':'duo-agent-orchestrator'})
        if path=='/':
            raw=(HERE/'index.html').read_text(encoding='utf-8').replace('__DUO_ORCH_TOKEN__',self.token).encode()
            self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8'); self.send_header('Content-Length',str(len(raw))); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(raw); return
        if not self.authorized(): return self.send_json(401,{'error':'unauthorized'})
        if path=='/api/status': return self.send_json(200,self.store.status())
        if path=='/api/tasks': return self.send_json(200,{'items':self.store.tasks()})
        if path=='/api/events':
            from urllib.parse import parse_qs
            q=parse_qs(urlparse(self.path).query); return self.send_json(200,{'items':self.store.events(int(q.get('after',['0'])[0]))})
        return self.send_json(404,{'error':'not_found'})
    def do_POST(self):
        if not self.authorized(): return self.send_json(401,{'error':'unauthorized'})
        path=urlparse(self.path).path
        try: data=self.body()
        except Exception as exc: return self.send_json(400,{'error':str(exc)})
        if path=='/api/tasks':
            title,prompt,role=data.get('title'),data.get('prompt'),data.get('role')
            if not safe_text(title,160) or not safe_text(prompt,8000) or role not in ROLES: return self.send_json(422,{'error':'title, prompt or role is invalid'})
            priority=data.get('priority',50)
            if not isinstance(priority,int) or not 0<=priority<=100: return self.send_json(422,{'error':'priority must be 0..100'})
            return self.send_json(201,{'task':self.store.create(title,prompt,role,priority)})
        if path.startswith('/api/tasks/') and path.endswith('/approve'):
            task_id=path.split('/')[-2]; task=self.store.approve(task_id)
            return self.send_json(200 if task else 404,{'task':task} if task else {'error':'not_found'})
        if path=='/api/control':
            paused=data.get('paused')
            if not isinstance(paused,bool): return self.send_json(422,{'error':'paused must be boolean'})
            self.store.control(paused); return self.send_json(200,self.store.status())
        return self.send_json(404,{'error':'not_found'})

def get_token():
    STATE.mkdir(parents=True,exist_ok=True); STATE.chmod(0o700)
    token=os.environ.get('DUO_ORCH_TOKEN')
    if token: return token
    if TOKEN_FILE.exists(): return TOKEN_FILE.read_text().strip()
    token=secrets.token_urlsafe(32); TOKEN_FILE.write_text(token+'\n'); TOKEN_FILE.chmod(0o600); return token

def serve(args):
    try: host=validate_bind_host(args.host)
    except ValueError as exc: raise SystemExit(str(exc))
    token=get_token(); Handler.token=token; Handler.store=Store()
    server=ThreadingHTTPServer((host,args.port),Handler)
    print(f'DUO Orchestrator: http://{args.host}:{args.port}',flush=True)
    if os.environ.get('DUO_ORCH_HIDE_TOKEN')=='1':
        print(f'Access token stored at {TOKEN_FILE} (mode 0600)',flush=True)
    else:
        print(f'Access token (shown once; also in {TOKEN_FILE}): {token}',flush=True)
    print('Queue starts PAUSED. Approve tasks in dashboard, then Resume.',flush=True)
    server.serve_forever()

def main():
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest='cmd',required=True)
    s=sub.add_parser('serve'); s.add_argument('--host',default=os.environ.get('DUO_ORCH_HOST','127.0.0.1')); s.add_argument('--port',type=int,default=int(os.environ.get('DUO_ORCH_PORT','8766')))
    w=sub.add_parser('worker'); w.add_argument('--once',action='store_true')
    st=sub.add_parser('status')
    a=p.parse_args(); store=Store()
    if a.cmd=='serve': serve(a)
    elif a.cmd=='status': print(json.dumps(store.status(),ensure_ascii=False,indent=2))
    elif a.cmd=='worker': Worker(store,a.once).run()
if __name__=='__main__': main()
