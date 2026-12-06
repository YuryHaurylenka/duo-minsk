import os, sqlite3, stat, subprocess, sys, tempfile, time, unittest
from pathlib import Path
from orchestrator import Handler, Store, build_codex_command, summarize_codex_event, terminate_process_group, validate_bind_host

class QueueTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.store=Store(Path(self.tmp.name)/'test.sqlite3')
    def tearDown(self): self.tmp.cleanup()
    def test_codex_command_uses_supported_default_model_and_read_only_sandbox(self):
        command=build_codex_command('/codex','security','review')
        self.assertIn('gpt-6-luna',command)
        self.assertIn('read-only',command)
        self.assertIn('approval_policy=\"never\"',command)
        self.assertEqual(command[-1],'review')
        self.assertNotIn('--dangerously-bypass-approvals-and-sandbox',command)
    def test_implementer_command_is_workspace_write_but_not_sandbox_bypass(self):
        command=build_codex_command('/codex','backend','implement')
        self.assertIn('workspace-write',command)
        self.assertNotIn('--dangerously-bypass-approvals-and-sandbox',command)
    def test_store_connection_context_closes_sqlite_handle(self):
        with self.store.connection() as db: db.execute('SELECT 1')
        with self.assertRaises(sqlite3.ProgrammingError): db.execute('SELECT 1')
    def test_module_import_does_not_initialize_default_state_store(self):
        self.assertIsNone(Handler.store)
    def test_store_directory_and_database_are_owner_only(self):
        self.assertEqual(stat.S_IMODE(self.store.path.parent.stat().st_mode),0o700)
        self.assertEqual(stat.S_IMODE(self.store.path.stat().st_mode),0o600)
    def test_bind_host_is_loopback_only(self):
        self.assertEqual(validate_bind_host('127.0.0.1'),'127.0.0.1')
        self.assertEqual(validate_bind_host('::1'),'::1')
        for host in ['0.0.0.0','192.168.1.10','localhost']:
            with self.assertRaises(ValueError): validate_bind_host(host)
    def test_worker_restart_marks_orphaned_running_tasks_failed(self):
        task=self.store.create('Interrupted','Prompt','qa'); self.store.approve(task['id']); self.store.control(False); self.store.claim()
        self.store.recover_stale_running()
        recovered=self.store.get(task['id'])
        self.assertEqual(recovered['status'],'failed')
        self.assertIn('Worker перезапущен',recovered['error'])
        self.assertEqual(self.store.events()[-1]['kind'],'recovered')
    def test_terminate_process_group_kills_child_holding_stdout(self):
        script="import subprocess,sys,time; child=subprocess.Popen([sys.executable,'-c','import time; time.sleep(60)']); print(child.pid,flush=True); time.sleep(60)"
        proc=subprocess.Popen([sys.executable,'-c',script],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,start_new_session=True)
        child_pid=int(proc.stdout.readline().strip())
        terminate_process_group(proc,grace=0.2)
        proc.stdout.close()
        self.assertIsNotNone(proc.poll())
        state=''
        for _ in range(20):
            state=subprocess.run(['ps','-o','stat=','-p',str(child_pid)],capture_output=True,text=True).stdout.strip()
            if not state or state.startswith('Z'): break
            time.sleep(0.1)
        self.assertTrue(not state or state.startswith('Z'),f'child process still running: {state}')
    def test_new_task_requires_approval_and_queue_starts_paused(self):
        task=self.store.create('Test task','Do a bounded test','qa')
        self.assertEqual(task['status'],'awaiting_approval'); self.assertTrue(self.store.is_paused()); self.assertIsNone(self.store.claim())
    def test_approved_task_is_claimed_only_after_resume(self):
        task=self.store.create('Test task','Do a bounded test','qa'); self.store.approve(task['id'])
        self.assertIsNone(self.store.claim()); self.store.control(False)
        claimed=self.store.claim(); self.assertEqual(claimed['id'],task['id']); self.assertEqual(claimed['status'],'running')
    def test_priority_orders_queued_tasks(self):
        low=self.store.create('Low','Prompt','qa',10); high=self.store.create('High','Prompt','backend',90)
        self.store.approve(low['id']); self.store.approve(high['id']); self.store.control(False)
        self.assertEqual(self.store.claim()['id'],high['id'])
    def test_progress_events_are_visible_in_event_journal(self):
        task=self.store.create('Test','Prompt','qa')
        self.store.progress(task['id'],'Запускает команду проверки',{'phase':'test'})
        self.assertEqual(self.store.events()[-1]['kind'],'agent_progress')
        self.assertEqual(self.store.events()[-1]['message'],'Запускает команду проверки')
    def test_codex_jsonl_events_are_summarized_without_leaking_command_text(self):
        line='{\"type\":\"item.started\",\"item\":{\"type\":\"command_execution\",\"command\":\"echo secret-token\"}}'
        summary=summarize_codex_event(line)
        self.assertEqual(summary,'Запускает команду проверки')
        self.assertNotIn('secret-token',summary)
    def test_finish_records_result_and_event(self):
        task=self.store.create('Test','Prompt','qa'); self.store.approve(task['id']); self.store.control(False); self.store.claim()
        self.store.finish(task['id'],0,'all checks passed')
        self.assertEqual(self.store.get(task['id'])['status'],'completed')
        self.assertTrue(any(e['kind']=='completed' for e in self.store.events()))

if __name__=='__main__': unittest.main()
