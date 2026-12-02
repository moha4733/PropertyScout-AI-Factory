"""Trusted launch gate: no task code executes until supervision owns this PID."""
import os
import sys

fd = int(sys.argv[1])
try:
    permitted = os.read(fd, 1) == b'1'
finally:
    os.close(fd)
if not permitted:
    sys.exit(125)
os.execvpe(sys.argv[2], sys.argv[2:], os.environ)
