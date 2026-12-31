"""Private resource-bound PDF worker; never import pypdf before guard admission."""
from __future__ import annotations

import io
import json
import os
import signal
import sys
from typing import Any
from pathlib import Path

MEMORY_LIMIT_BYTES = 128 * 1024 * 1024
MAX_INPUT_BYTES = 8 * 1024 * 1024
MAX_TEXT_CHARS = 12_000
MAX_PAGES = 250


def _linux_guard(parent_pid: int) -> None:
    """No subprocesses or hard-limit changes; unsupported ABIs fail closed."""
    if sys.platform != "linux":
        raise RuntimeError("Linux guard unavailable")
    import ctypes as c
    import errno
    import platform
    import resource

    # Linux audit architectures and syscall numbers are ABI-specific. Reject
    # unknown architectures rather than silently allowing a weak filter.
    specs = {
        "x86_64": (0xC000003E, (56, 57, 58, 435, 59, 322, 109, 112, 160, 302)),
    }
    spec = specs.get(platform.machine().lower())
    if spec is None:
        raise RuntimeError("unsupported Linux ABI")
    arch, denied = spec

    for key, ceiling in (
        (resource.RLIMIT_AS, MEMORY_LIMIT_BYTES),
        (resource.RLIMIT_CPU, 6),
        (resource.RLIMIT_CORE, 0),
    ):
        soft, hard = resource.getrlimit(key)
        cap = min([ceiling] + [x for x in (soft, hard) if x != resource.RLIM_INFINITY])
        resource.setrlimit(key, (cap, cap))
        if resource.getrlimit(key) != (cap, cap):
            raise RuntimeError("resource limit not established")

    class Filter(c.Structure):
        _fields_ = [("code", c.c_ushort), ("jt", c.c_ubyte),
                    ("jf", c.c_ubyte), ("k", c.c_uint32)]

    class Program(c.Structure):
        _fields_ = [("len", c.c_ushort), ("filter", c.POINTER(Filter))]

    kill = 0x80000000  # SECCOMP_RET_KILL_PROCESS
    deny = 0x00050000 | errno.EPERM
    allow = 0x7FFF0000
    # seccomp_data.arch offset 4; nr offset 0. Reject x32 syscall ABI.
    rows = [(0x20, 0, 0, 4), (0x15, 1, 0, arch), (0x06, 0, 0, kill),
            (0x20, 0, 0, 0), (0x45, 0, 1, 0x40000000), (0x06, 0, 0, kill)]
    for number in denied:
        rows.extend([(0x15, 0, 1, number), (0x06, 0, 0, deny)])
    rows.append((0x06, 0, 0, allow))
    filters = (Filter * len(rows))(*(Filter(*row) for row in rows))
    program = Program(len(rows), filters)
    libc = c.CDLL(None, use_errno=True)
    prctl = libc.prctl
    prctl.restype = c.c_int
    prctl.argtypes = [c.c_int, c.c_ulong, c.c_ulong, c.c_ulong, c.c_ulong]
    # Kill this single worker if the supervising process dies. Check both
    # sides of installation to close the parent-exit race.
    if os.getppid() != parent_pid or prctl(1, signal.SIGKILL, 0, 0, 0) != 0 or os.getppid() != parent_pid:
        raise RuntimeError("supervisor death containment unavailable")
    if prctl(38, 1, 0, 0, 0) != 0:  # PR_SET_NO_NEW_PRIVS
        raise OSError(c.get_errno(), "cannot enable no_new_privs")
    if prctl(22, 2, c.addressof(program), 0, 0) != 0:  # PR_SET_SECCOMP, FILTER
        raise OSError(c.get_errno(), "cannot enforce subprocess denial")


WINDOWS_FLAGS = 0x0008 | 0x0100 | 0x0200 | 0x2000


def windows_extended_type() -> Any:
    """ABI declaration shared by parent and independent child readback."""
    import ctypes as c
    from ctypes import wintypes as w

    class Basic(c.Structure):
        _fields_ = [
            ("process_time", c.c_longlong), ("job_time", c.c_longlong),
            ("flags", w.DWORD), ("min_ws", c.c_size_t), ("max_ws", c.c_size_t),
            ("active", w.DWORD), ("affinity", c.c_size_t),
            ("priority", w.DWORD), ("scheduling", w.DWORD),
        ]

    class IO(c.Structure):
        _fields_ = [(f"n{i}", c.c_ulonglong) for i in range(6)]

    class Extended(c.Structure):
        _fields_ = [("basic", Basic), ("io", IO),
                    ("process_memory", c.c_size_t), ("job_memory", c.c_size_t),
                    ("peak_process", c.c_size_t), ("peak_job", c.c_size_t)]

    return Extended


def windows_limits_match(limits: Any) -> bool:
    return bool(limits.basic.flags == WINDOWS_FLAGS
                and limits.basic.active == 1
                and limits.process_memory == MEMORY_LIMIT_BYTES
                and limits.job_memory == MEMORY_LIMIT_BYTES)


def arm_worker_guard(parent_pid: int) -> str:
    if sys.platform == "win32":
        # The parent verified native Job Object membership before releasing
        # the one-byte gate. Do not let this script be invoked ungated.
        import ctypes as c
        from ctypes import wintypes as w

        k = c.WinDLL("kernel32", use_last_error=True)
        k.GetCurrentProcess.restype = w.HANDLE
        k.IsProcessInJob.argtypes = [w.HANDLE, w.HANDLE, c.POINTER(w.BOOL)]
        k.IsProcessInJob.restype = w.BOOL
        k.QueryInformationJobObject.argtypes = [w.HANDLE, c.c_int, c.c_void_p, w.DWORD, c.c_void_p]
        k.QueryInformationJobObject.restype = w.BOOL
        inside = w.BOOL()
        if not k.IsProcessInJob(k.GetCurrentProcess(), None, c.byref(inside)) or not inside.value:
            raise RuntimeError("worker is not in a Windows Job")
        limits = windows_extended_type()()
        if (not k.QueryInformationJobObject(None, 9, c.byref(limits), c.sizeof(limits), None)
                or not windows_limits_match(limits)):
            raise RuntimeError("worker native PDF Job limits unverified")
        return "windows-job"
    if sys.platform == "linux":
        _linux_guard(parent_pid)
        return "linux-rlimit-seccomp"
    raise RuntimeError("unsupported PDF containment platform")


def _extract(path: Path) -> str:
    # This function runs entirely inside an admitted worker. Size and page
    # caps complement OS containment; they do not replace it.
    from pypdf import PdfReader

    if not path.is_file():
        raise ValueError("input is not a regular file")
    with path.open("rb") as source:
        data = source.read(MAX_INPUT_BYTES + 1)
    if len(data) > MAX_INPUT_BYTES:
        raise ValueError("input exceeds PDF byte limit")
    reader = PdfReader(io.BytesIO(data))
    if reader.is_encrypted or len(reader.pages) > MAX_PAGES:
        raise ValueError("encrypted PDF or page budget exceeded")
    parts: list[str] = []
    remaining = MAX_TEXT_CHARS
    for page in reader.pages:
        if remaining <= 0:
            break
        if parts:
            remaining -= 1
        if remaining <= 0:
            break
        text = (page.extract_text() or "")[:remaining]
        parts.append(text)
        remaining -= len(text)
    return "\n".join(parts)


def main() -> int:
    if len(sys.argv) != 4 or sys.stdin.buffer.read(1) != b"1":
        return 2
    try:
        guard = arm_worker_guard(int(sys.argv[3]))
        # A trusted explicit purelib path avoids Windows venv launcher child
        # processes and suppresses all site/.pth initialization before admission.
        sys.path.append(sys.argv[2])
        text = _extract(Path(sys.argv[1]))
        # ASCII JSON has a deterministic upper bound of 12 bytes per character.
        sys.stdout.write(json.dumps({"guard": guard, "text": text}, ensure_ascii=True))
        sys.stdout.flush()
        return 0
    except Exception:
        # Never serialize parser internals or untrusted PDF contents on errors.
        return 2


if __name__ == "__main__":
    sys.exit(main())
