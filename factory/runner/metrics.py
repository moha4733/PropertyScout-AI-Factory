"""Persistent, allowlisted measurements for runner jobs."""

from contextlib import closing
import json
import sqlite3
from statistics import median


class Metrics:
    def __init__(self, state_dir):
        self.path = state_dir / 'metrics.sqlite'

    def _connect(self):
        return sqlite3.connect(self.path, timeout=0)

    def record(self, job):
        timing = job['_metrics']
        questions = job.get('questions', [])
        record = {
            'run_id': job['run_id'],
            'issue_number': job['issue_number'],
            'status': job['status'],
            'error_code': (job.get('error') or {}).get('code'),
            'started_at': timing.get('started_at'),
            'finished_at': job.get('finished_at'),
            'execution_seconds': timing.get('execution_seconds'),
            'validation_seconds': timing.get('validation_seconds'),
            'delivery_seconds': timing.get('delivery_seconds'),
            'question_count': len(questions),
            'continuation_count': sum(bool(q.get('answer_comment_id')) for q in questions),
            'validation_status': job.get('validation', {}).get('status'),
            'flag_count': len(job['flags']) if 'flags' in job else None,
        }
        duration = record['execution_seconds']
        with closing(self._connect()) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS metrics (run_id TEXT PRIMARY KEY,'
                       ' created_at TEXT NOT NULL, status TEXT NOT NULL, duration REAL, data TEXT NOT NULL)')
            db.execute('INSERT OR REPLACE INTO metrics VALUES (?,?,?,?,?)',
                       (record['run_id'], job['created_at'], record['status'], duration, json.dumps(record)))

    def summary(self):
        counts, middle, maximum, recent = {}, [], None, []
        if self.path.exists():
            with closing(self._connect()) as db, db:
                db.execute('BEGIN')
                if db.execute("SELECT 1 FROM sqlite_master WHERE name='metrics'").fetchone():
                    counts = dict(db.execute('SELECT status, COUNT(*) FROM metrics GROUP BY status'))
                    count, maximum = db.execute('SELECT COUNT(duration), MAX(duration) FROM metrics').fetchone()
                    if count:
                        middle = [row[0] for row in db.execute(
                            'SELECT duration FROM metrics WHERE duration IS NOT NULL'
                            ' ORDER BY duration LIMIT ? OFFSET ?', (2 - count % 2, (count - 1) // 2))]
                    recent = [json.loads(row[0]) for row in db.execute(
                        'SELECT data FROM metrics ORDER BY created_at DESC, run_id DESC LIMIT 20')]
        return {
            'runs_per_status': counts,
            'median_duration_seconds': median(middle) if middle else None,
            'max_duration_seconds': maximum,
            'recent_runs': recent,
        }
