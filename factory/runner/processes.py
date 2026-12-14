"""Fail-closed process supervision, not a security containment boundary.

A launch gate establishes a census before untrusted code runs. Birth identities,
ancestry and an inherited non-secret marker retain ownership across setsid/reparenting.
Unknown new processes are never killed; they prevent verified cleanup.
"""
import ctypes
from dataclasses import dataclass
import errno
import os
from pathlib import Path
import signal
import sys
import time
import uuid

MARKER = 'FACTORY_RUNNER_PROCESS_TOKEN'


# macOS starts Spotlight importers (children of launchd, pid 1) for files an agent writes. pid 1 belongs to root, so it is
# absent from this same-user census and such a helper would stay "unattributed" and fail every cleanup. Only these exact,
# system-protected executables, and only as direct children of launchd, are treated as unrelated. Everything else that
# cannot be attributed still fails closed.
LAUNCHD_HELPERS = frozenset({
    '/System/Library/Frameworks/CoreServices.framework/Versions/A/Frameworks/Metadata.framework/Versions/A/Support/mdworker_shared',
    # Suspected (not confirmed) cause of cleanup_failed in run issue-41-7700316811: the per-user preferences daemon is
    # started on demand by launchd while a task runs. Process ownership and the task marker are evaluated first, so a
    # task-owned or marked process at this path is still owned and killed; only an unmarked direct child of launchd is exempt.
    '/usr/sbin/cfprefsd',
})
DIAGNOSTIC_LIMIT = 5
DIAGNOSTIC_LINE_LIMIT = 200


class CleanupUnverified(RuntimeError):
    pass


@dataclass(frozen=True)
class Entry:
    pid: int
    parent: int
    birth: object
    zombie: bool

    @property
    def identity(self):
        return self.pid, self.birth


class BSDInfo(ctypes.Structure):
    _fields_ = [(name, ctypes.c_uint32) for name in
                'flags status xstatus pid ppid uid gid ruid rgid svuid svgid rfu'.split()] + [
        ('comm', ctypes.c_char * 16), ('name', ctypes.c_char * 32)] + [
        (name, ctypes.c_uint32) for name in 'nfiles pgid pjobc tdev tpgid'.split()] + [
        ('nice', ctypes.c_int32), ('seconds', ctypes.c_uint64), ('microseconds', ctypes.c_uint64)]


class Census:
    def __init__(self):
        if sys.platform == 'darwin':
            self.lib = ctypes.CDLL('/usr/lib/libproc.dylib', use_errno=True)
            self.lib.proc_listpids.argtypes = [ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_int]
            self.lib.proc_pidinfo.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_uint64,
                                             ctypes.c_void_p, ctypes.c_int]
            self.lib.proc_pidpath.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32]
            self.libc = ctypes.CDLL('/usr/lib/libSystem.B.dylib', use_errno=True)
            self.libc.sysctl.argtypes = [ctypes.POINTER(ctypes.c_int), ctypes.c_uint,
                                        ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t),
                                        ctypes.c_void_p, ctypes.c_size_t]
        elif sys.platform != 'linux':
            raise CleanupUnverified('Process census is unsupported on this platform')

    def snapshot(self):
        if sys.platform == 'darwin':
            size = self.lib.proc_listpids(4, os.geteuid(), None, 0)
            if size <= 0:
                raise CleanupUnverified('Process enumeration unavailable')
            buffer = (ctypes.c_int * (size // 4 + 1024))()
            count = self.lib.proc_listpids(4, os.geteuid(), buffer, ctypes.sizeof(buffer))
            if count <= 0 or count >= ctypes.sizeof(buffer):
                raise CleanupUnverified('Incomplete process enumeration')
            pids = [p for p in buffer[:count // 4] if p]
        else:
            pids = [int(p.name) for p in Path('/proc').iterdir() if p.name.isdigit()
                    and p.stat().st_uid == os.geteuid()]
        entries = {}
        for pid in pids:
            entry = self.entry(pid)
            if entry is not None:
                entries[pid] = entry
        return entries

    def entry(self, pid):
        if sys.platform == 'darwin':
            info = BSDInfo()
            count = self.lib.proc_pidinfo(pid, 3, 0, ctypes.byref(info), ctypes.sizeof(info))
            if count != ctypes.sizeof(info):
                if ctypes.get_errno() == errno.ESRCH:
                    return None
                raise CleanupUnverified('Process identity unavailable')
            if info.uid != os.geteuid():
                return None
            return Entry(pid, info.ppid, (info.seconds, info.microseconds), info.status == 5)
        try:
            path = Path('/proc') / str(pid)
            if path.stat().st_uid != os.geteuid():
                return None
            fields = (path / 'stat').read_text().rsplit(')', 1)[1].split()
            return Entry(pid, int(fields[1]), fields[19], fields[0] == 'Z')
        except FileNotFoundError:
            return None

    def path(self, pid):
        """Absolute executable path of a live process, or None when it cannot be read."""
        if sys.platform != 'darwin':
            return None
        buffer = ctypes.create_string_buffer(4096)
        length = self.lib.proc_pidpath(pid, buffer, ctypes.sizeof(buffer))
        return buffer.value.decode('utf-8', 'replace') if length > 0 else None

    def marked(self, entry, token):
        # Never retain/log argv, environment or credential values.
        try:
            if sys.platform == 'darwin':
                mib = (ctypes.c_int * 3)(1, 49, entry.pid)  # KERN_PROCARGS2
                size = ctypes.c_size_t()
                if self.libc.sysctl(mib, 3, None, ctypes.byref(size), None, 0):
                    raise OSError(ctypes.get_errno(), 'Process marker unavailable')
                buffer = ctypes.create_string_buffer(size.value)
                if self.libc.sysctl(mib, 3, buffer, ctypes.byref(size), None, 0):
                    raise OSError(ctypes.get_errno(), 'Process marker unavailable')
                raw = buffer.raw[:size.value]
            else:
                raw = (Path('/proc') / str(entry.pid) / 'environ').read_bytes()
            return (MARKER + '=' + token).encode() in raw.split(b'\0')
        except OSError:
            # Unreadable new live processes remain unknown, hence admission stays closed.
            return False


class Supervisor:
    def __init__(self):
        self.census = Census()
        self.token = uuid.uuid4().hex
        self.unrelated = {e.identity for e in self.census.snapshot().values()}
        self.owned = set()
        self.uncertain = False
        self.unattributed = []

    def diagnostics(self):
        """Bounded description of the last unattributed processes: pid, parent and executable path only.

        Never includes arguments, environment values or marker data."""
        lines = []
        for entry in self.unattributed[:DIAGNOSTIC_LIMIT]:
            try:
                path = self.census.path(entry.pid)
            except Exception:
                path = None
            path = ''.join(c if c.isprintable() else '?' for c in str(path or 'unknown'))[:160]
            lines.append(f'pid {int(entry.pid)} parent {int(entry.parent)} executable {path}'[:DIAGNOSTIC_LINE_LIMIT])
        if len(self.unattributed) > DIAGNOSTIC_LIMIT:
            lines.append(f'and {len(self.unattributed) - DIAGNOSTIC_LIMIT} more')
        return lines

    def attach(self, pid):
        entry = self.census.entry(pid)
        if entry is None:
            raise CleanupUnverified('Launch gate disappeared before ownership was established')
        self.owned.add(entry.identity)
        self.scan()

    def scan(self):
        try:
            entries = self.census.snapshot()
            pending = {p: e for p, e in entries.items()
                       if not e.zombie and e.identity not in self.owned | self.unrelated}
            # Marker survives leader exit, reparenting and a new process session.
            for pid, entry in list(pending.items()):
                if self.census.marked(entry, self.token):
                    self.owned.add(entry.identity)
                    del pending[pid]
            changed = True
            while changed:
                changed = False
                for pid, entry in list(pending.items()):
                    parent = entries.get(entry.parent)
                    if parent and parent.identity in self.owned | self.unrelated:
                        target = self.owned if parent.identity in self.owned else self.unrelated
                        target.add(entry.identity)
                        del pending[pid]
                        changed = True
            for pid, entry in list(pending.items()):
                if entry.parent == 1 and self.census.path(pid) in LAUNCHD_HELPERS:
                    self.unrelated.add(entry.identity)
                    del pending[pid]
            live = [e for e in entries.values() if not e.zombie and e.identity in self.owned]
            return live, list(pending.values())
        except Exception:
            self.uncertain = True
            raise CleanupUnverified('Complete process census unavailable') from None

    def send(self, entries, sig):
        for entry in entries:
            current = self.census.entry(entry.pid)
            if current is not None and not current.zombie and current.identity == entry.identity:
                try:
                    os.kill(entry.pid, sig)
                except ProcessLookupError:
                    pass

    def cleanup(self, process, grace):
        # Freeze/rescan before TERM; rescan during TERM too, including handler forks.
        try:
            for _ in range(8):
                live, _ = self.scan()
                self.send(live, signal.SIGSTOP)
                again, _ = self.scan()
                if {e.identity for e in again} <= {e.identity for e in live}:
                    break
            self.send(again, signal.SIGTERM)
            self.send(again, signal.SIGCONT)
            until = time.monotonic() + grace
            while time.monotonic() < until:
                self.scan()
                time.sleep(min(0.01, max(0, until - time.monotonic())))
            deadline, clean = time.monotonic() + 2, 0
            while time.monotonic() < deadline:
                process.poll()  # Reap leader before interpreting later census results.
                live, unknown = self.scan()
                self.unattributed = list(unknown)
                self.send(live, signal.SIGSTOP)
                self.send(live, signal.SIGKILL)
                clean = clean + 1 if not live and not unknown else 0
                if clean >= 2:
                    process.wait(timeout=1)
                    if self.uncertain:
                        raise CleanupUnverified('Earlier process visibility was incomplete')
                    return
                time.sleep(0.02)
            raise CleanupUnverified('Live owned or unattributed processes remain')
        except Exception:
            self.uncertain = True
            # Best effort only for previously proven identities; never kill unknowns.
            for pid, birth in self.owned:
                try:
                    self.send([Entry(pid, 0, birth, False)], signal.SIGKILL)
                except OSError:
                    pass
            process.poll()
            raise CleanupUnverified('Process cleanup could not be verified') from None
