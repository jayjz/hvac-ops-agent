"""Bounded subprocess transport for PDF extraction; no in-process parser fallback."""
from __future__ import annotations

import json
import os
import signal
import stat
import subprocess
import sys
import sysconfig
import tempfile
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from core.pdf_worker import (MEMORY_LIMIT_BYTES, MAX_TEXT_CHARS, WINDOWS_FLAGS,
                             windows_extended_type, windows_limits_match)

MAX_OUTPUT_BYTES = 192 * 1024
DEADLINE_SECONDS = 8.0
_slot = threading.BoundedSemaphore(1)
_poisoned = False
_poisoned_fd: int | None = None


class PdfRejected(RuntimeError):
    """Input unavailable because the guarded parser could not complete."""


def _platform() -> str:
    return sys.platform


@contextmanager
def _admission() -> Iterator[None]:
    # One per application process and one per shared system temp namespace.
    # Nonblocking: overload rejects input instead of accumulating a queue.
    global _poisoned_fd
    if not _slot.acquire(blocking=False):
        raise PdfRejected("PDF parser busy")
    fd: int | None = None
    locked = False
    try:
        if _poisoned:
            raise PdfRejected("PDF containment recovery requires restart")
        filename = Path(tempfile.gettempdir()) / "thermalledger-pdf-parser-v1.lock"
        flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
        try:
            fd = os.open(filename, flags, 0o600)
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode):
                raise OSError("lock target is not a regular file")
            if sys.platform == "win32":
                import msvcrt

                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                if info.st_uid != os.getuid() or info.st_mode & 0o022:
                    raise OSError("lock target not owned exclusively")
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            locked = True
        except OSError as e:
            raise PdfRejected("PDF parser busy or guard unavailable") from e
        yield
    finally:
        try:
            if fd is not None and locked and _poisoned:
                # Retain inter-process exclusion when a worker cannot be proved dead.
                # Restart is an explicit recovery boundary; never admit replacement work.
                _poisoned_fd = fd
            elif fd is not None:
                try:
                    if locked and sys.platform == "win32":
                        import msvcrt

                        os.lseek(fd, 0, os.SEEK_SET)
                        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
                finally:
                    os.close(fd)
        finally:
            _slot.release()


class _WindowsJob:
    """Native process + aggregate commit ceiling, one process, kill on close."""

    _k: Any
    _handle: Any

    def __init__(self, pid: int) -> None:
        if sys.platform != "win32":
            raise PdfRejected("Windows PDF Job unavailable")
        import ctypes as c
        from ctypes import wintypes as w

        Extended = windows_extended_type()
        k = c.WinDLL("kernel32", use_last_error=True)
        k.CreateJobObjectW.argtypes = [c.c_void_p, w.LPCWSTR]
        k.CreateJobObjectW.restype = w.HANDLE
        k.SetInformationJobObject.argtypes = [w.HANDLE, c.c_int, c.c_void_p, w.DWORD]
        k.SetInformationJobObject.restype = w.BOOL
        k.QueryInformationJobObject.argtypes = [w.HANDLE, c.c_int, c.c_void_p, w.DWORD, c.c_void_p]
        k.QueryInformationJobObject.restype = w.BOOL
        k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
        k.OpenProcess.restype = w.HANDLE
        k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
        k.AssignProcessToJobObject.restype = w.BOOL
        k.IsProcessInJob.argtypes = [w.HANDLE, w.HANDLE, c.POINTER(w.BOOL)]
        k.IsProcessInJob.restype = w.BOOL
        k.TerminateJobObject.argtypes = [w.HANDLE, w.UINT]
        k.TerminateJobObject.restype = w.BOOL
        k.CloseHandle.argtypes = [w.HANDLE]
        k.CloseHandle.restype = w.BOOL
        self._k = k
        self._handle = k.CreateJobObjectW(None, None)
        if not self._handle:
            raise PdfRejected("Windows PDF Job Object unavailable")
        try:
            # ACTIVE_PROCESS | PROCESS_MEMORY | JOB_MEMORY | KILL_ON_JOB_CLOSE.
            # No BREAKAWAY flags. One active process means no descendants.
            requested = Extended()
            requested.basic.flags = WINDOWS_FLAGS
            requested.basic.active = 1
            requested.process_memory = MEMORY_LIMIT_BYTES
            requested.job_memory = MEMORY_LIMIT_BYTES
            if not k.SetInformationJobObject(self._handle, 9, c.byref(requested), c.sizeof(requested)):
                raise PdfRejected("Windows PDF Job limits unavailable")
            observed = Extended()
            if not k.QueryInformationJobObject(self._handle, 9, c.byref(observed), c.sizeof(observed), None):
                raise PdfRejected("Windows PDF Job limits unverified")
            if not windows_limits_match(observed):
                raise PdfRejected("Windows PDF Job limit readback mismatch")
            process = k.OpenProcess(0x0100 | 0x0001 | 0x1000, False, pid)
            if not process:
                raise PdfRejected("Windows PDF worker process unavailable")
            try:
                member = w.BOOL()
                if (not k.AssignProcessToJobObject(self._handle, process)
                        or not k.IsProcessInJob(process, self._handle, c.byref(member))
                        or not member.value):
                    raise PdfRejected("Windows PDF Job assignment failed")
            finally:
                k.CloseHandle(process)
        except BaseException:
            self.close()
            raise

    def close(self) -> None:
        if self._handle:
            # Even if explicit termination reports failure, KILL_ON_JOB_CLOSE
            # independently terminates the assigned worker on final handle close.
            self._k.TerminateJobObject(self._handle, 1)
            self._k.CloseHandle(self._handle)
            self._handle = None


def _run_worker(worker: Path, file: Path, *, timeout: float = DEADLINE_SECONDS) -> str:
    """Private trusted worker runner. The public extraction path is fixed."""
    global _poisoned
    platform = _platform()
    if platform not in {"win32", "linux"}:
        raise PdfRejected("unsupported PDF containment platform")
    if not 0 < timeout <= DEADLINE_SECONDS:
        raise PdfRejected("invalid PDF deadline")
    expected_guard = "windows-job" if platform == "win32" else "linux-rlimit-seccomp"
    with _admission():
        # Do not propagate the service environment (tokens, provider keys,
        # Python path, etc.). Only system startup/temp/locale variables.
        keys = ("SystemRoot", "WINDIR", "TEMP", "TMP", "TMPDIR", "LANG", "LC_ALL")
        env = {k: os.environ[k] for k in keys if k in os.environ}
        deadline = time.monotonic() + timeout
        creationflags = 0
        if sys.platform == "win32":
            creationflags = subprocess.CREATE_NO_WINDOW
        try:
            proc = subprocess.Popen(
                [getattr(sys, "_base_executable", sys.executable), "-I", "-B", "-S", str(worker.resolve()),
                 str(file.resolve()), sysconfig.get_path("purelib"), str(os.getpid())],
                shell=False, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL, env=env,
                start_new_session=platform == "linux",
                creationflags=creationflags,
            )
        except OSError as exc:
            raise PdfRejected("PDF worker launch failed") from exc
        job: _WindowsJob | None = None
        reader: threading.Thread | None = None
        output: list[bytes] = []
        try:
            if platform == "win32":
                job = _WindowsJob(proc.pid)
            stdin, stdout = proc.stdin, proc.stdout
            assert stdin is not None and stdout is not None
            # Read no more than the maximum JSON frame. If a worker floods
            # stdout, its pipe fills and the deadline kills the process.
            def read_bounded() -> None:
                try:
                    output.append(stdout.read(MAX_OUTPUT_BYTES + 1))
                except OSError:
                    pass

            reader = threading.Thread(target=read_bounded, daemon=True)
            reader.start()
            # Crucial: untrusted bytes cannot be opened before native guard
            # assignment (Windows) or successful self-guard (Linux worker).
            if time.monotonic() >= deadline:
                raise PdfRejected("PDF parser deadline exceeded before admission")
            stdin.write(b"1")
            stdin.close()
            try:
                proc.wait(timeout=max(0, deadline - time.monotonic()))
            except subprocess.TimeoutExpired as exc:
                raise PdfRejected("PDF parser deadline exceeded") from exc
            reader.join(timeout=1)
            if proc.returncode != 0 or reader.is_alive() or len(output) != 1 or len(output[0]) > MAX_OUTPUT_BYTES:
                raise PdfRejected("PDF parser rejected input or resource limit")
            try:
                result = json.loads(output[0])
            except (ValueError, UnicodeError) as exc:
                raise PdfRejected("PDF worker invalid response") from exc
            if (not isinstance(result, dict) or set(result) != {"guard", "text"}
                    or result.get("guard") != expected_guard
                    or not isinstance(result.get("text"), str)
                    or len(result["text"]) > MAX_TEXT_CHARS):
                raise PdfRejected("PDF worker result not qualified")
            return result["text"]
        except OSError as exc:
            raise PdfRejected("PDF guard transport failed") from exc
        finally:
            if job is not None:
                job.close()
            if proc.poll() is None:
                try:
                    if sys.platform == "linux":
                        os.killpg(proc.pid, signal.SIGKILL)
                    else:
                        proc.kill()
                except ProcessLookupError:
                    pass
                except OSError:
                    _poisoned = True
                try:
                    proc.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    _poisoned = True
            if reader is not None:
                reader.join(timeout=1)
                if reader.is_alive():
                    _poisoned = True
            if proc.stdin is not None:
                try:
                    proc.stdin.close()
                except OSError:
                    pass
            if proc.stdout is not None and (reader is None or not reader.is_alive()):
                proc.stdout.close()
            if _poisoned:
                raise PdfRejected("PDF containment recovery requires restart")


def extract_pdf(file: Path) -> str:
    """Extract from an untrusted PDF only through the qualified OS guard."""
    return _run_worker(Path(__file__).with_name("pdf_worker.py"), file)
