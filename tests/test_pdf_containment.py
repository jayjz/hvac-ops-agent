"""Synthetic-only negative controls: prove parser containment without a hostile PDF."""
from __future__ import annotations

import os
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any

import pytest

from core.pdf_containment import PdfRejected, _run_worker, extract_pdf
from tests.test_pdf_dependency import _write_two_page_pdf


def test_guarded_benign_extraction(tmp_path: Path) -> None:
    path = tmp_path / "small.pdf"
    _write_two_page_pdf(path)
    assert extract_pdf(path) == "Synthetic AHU inventory\nSynthetic installation schedule"


def test_invalid_input_fails_closed(tmp_path: Path) -> None:
    path = tmp_path / "not.pdf"
    path.write_bytes(b"not a PDF")
    with pytest.raises(PdfRejected):
        extract_pdf(path)


def _controlled_worker(tmp_path: Path, body: str) -> Path:
    # Test hooks are private and passed only a test-authored worker. The public
    # extractor has a fixed worker entrypoint and never executes PDF-supplied code.
    guard = Path(__file__).resolve().parents[1] / "core" / "pdf_worker.py"
    p = tmp_path / "controlled.py"
    p.write_text(
        "import importlib.util, json, sys, time, subprocess, pathlib\n"
        "assert sys.stdin.buffer.read(1) == b'1'\n"
        f"spec=importlib.util.spec_from_file_location('guard', {str(guard)!r})\n"
        "g=importlib.util.module_from_spec(spec); spec.loader.exec_module(g)\n"
        "kind=g.arm_worker_guard(int(sys.argv[3]))\n"
        + body,
        encoding="utf-8",
    )
    return p


def test_memory_ceiling_rejects_large_allocation_and_recovers(tmp_path: Path) -> None:
    p = _controlled_worker(tmp_path,
        "try:\n"
        "    a=bytearray(g.MEMORY_LIMIT_BYTES + 32*1024*1024)\n"
        "except MemoryError:\n"
        "    print(json.dumps({\'guard\':kind,\'text\':\'memory blocked\'})); sys.exit(0)\n"
        "print(json.dumps({'guard':kind,'text':'LIMIT FAILED'}))\n")
    assert _run_worker(p, tmp_path / "unused", timeout=4) == "memory blocked"
    test_guarded_benign_extraction(tmp_path)


def test_deadline_terminates_and_recovers(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from core import pdf_containment

    marker = tmp_path / "worker-pid.txt"
    p = _controlled_worker(tmp_path, f"pathlib.Path({str(marker)!r}).write_text(str(__import__('os').getpid()))\ntime.sleep(30)\n")
    # Preserve the original process object/OS handle. Reopening a bare PID
    # after termination is unsafe because the identifier can already be reused.
    original = pdf_containment.subprocess.Popen
    launched: list[subprocess.Popen[bytes]] = []

    def observe(*args: Any, **kwargs: Any) -> subprocess.Popen[bytes]:
        process = original(*args, **kwargs)
        launched.append(process)
        return process

    monkeypatch.setattr(pdf_containment.subprocess, "Popen", observe)
    with pytest.raises(PdfRejected, match="deadline"):
        _run_worker(p, tmp_path / "unused", timeout=2)
    assert launched[0].pid == int(marker.read_text())
    assert launched[0].wait(timeout=0) != 0
    test_guarded_benign_extraction(tmp_path)


def test_process_creation_is_blocked(tmp_path: Path) -> None:
    marker = tmp_path / "unexpected-child.txt"
    command = f"open({str(marker)!r}, 'w').write('bad')"
    p = _controlled_worker(tmp_path,
        "try:\n"
        f"    subprocess.run([sys.executable,'-I','-c',{command!r}], check=True)\n"
        "except (OSError, subprocess.CalledProcessError):\n"
        "    print(json.dumps({'guard':kind,'text':'child blocked'})); sys.exit(0)\n"
        "print(json.dumps({'guard':kind,'text':'LIMIT FAILED'}))\n")
    assert _run_worker(p, tmp_path / "unused", timeout=4) == "child blocked"
    assert not marker.exists()


def test_parent_output_bound(tmp_path: Path) -> None:
    p = _controlled_worker(tmp_path, "print('x' * 250000)\n")
    with pytest.raises(PdfRejected):
        _run_worker(p, tmp_path / "unused", timeout=4)


def test_concurrency_fails_closed(tmp_path: Path) -> None:
    p = _controlled_worker(tmp_path, "time.sleep(2)\nprint(json.dumps({'guard':kind,'text':'first'}))\n")
    results: list[str] = []
    launched = threading.Event()

    def first() -> None:
        launched.set()
        results.append(_run_worker(p, tmp_path / "unused", timeout=4))

    thread = threading.Thread(target=first)
    thread.start()
    assert launched.wait(1)
    # Wait until the nonblocking admission gate is held, not an arbitrary sleep.
    from core import pdf_containment
    import time
    deadline = time.monotonic() + 1
    while pdf_containment._slot.acquire(blocking=False):
        pdf_containment._slot.release()
        assert time.monotonic() < deadline
        time.sleep(0.01)
    with pytest.raises(PdfRejected, match="busy"):
        _run_worker(p, tmp_path / "unused", timeout=4)
    # A distinct application process must also be rejected by the OS lock.
    root = Path(__file__).resolve().parents[1]
    code = ("import sys;sys.path.insert(0, " + repr(str(root)) + ");"
            "from core.pdf_containment import _admission, PdfRejected\n"
            "try:\n with _admission(): pass\n"
            "except PdfRejected:\n sys.exit(8)\n")
    assert subprocess.run([getattr(sys, "_base_executable", sys.executable), "-I", "-B", "-S", "-c", code],
                          timeout=2, check=False).returncode == 8
    thread.join(5)
    assert results == ["first"]
    assert not thread.is_alive()


def test_unsupported_platform_does_not_launch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from core import pdf_containment
    monkeypatch.setattr(pdf_containment, "_platform", lambda: "unsupported")
    with pytest.raises(PdfRejected, match="unsupported"):
        _run_worker(tmp_path / "absent.py", tmp_path / "unused", timeout=1)


def test_guard_failure_cannot_open_input(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    if sys.platform != "win32":
        pytest.skip("native Windows pre-admission assignment control")
    from core import pdf_containment

    marker = tmp_path / "parsed.txt"
    p = _controlled_worker(tmp_path, f"pathlib.Path({str(marker)!r}).write_text('bad')\n")
    def reject(_pid: int) -> None:
        raise PdfRejected("guard unavailable")

    monkeypatch.setattr(pdf_containment, "_WindowsJob", reject)
    with pytest.raises(PdfRejected, match="guard unavailable"):
        _run_worker(p, tmp_path / "unused", timeout=2)
    assert not marker.exists()


def test_input_size_rejects_and_recovers(tmp_path: Path) -> None:
    from core.pdf_worker import MAX_INPUT_BYTES

    oversized = tmp_path / "oversized.pdf"
    with oversized.open("wb") as stream:
        stream.write(b"%PDF-1.4\n")
        stream.truncate(MAX_INPUT_BYTES + 1)
    with pytest.raises(PdfRejected):
        extract_pdf(oversized)
    test_guarded_benign_extraction(tmp_path)


def test_linux_guard_rejects_limit_changes(tmp_path: Path) -> None:
    if sys.platform != "linux":
        pytest.skip("Linux seccomp limit-control falsifier")
    p = _controlled_worker(tmp_path,
        "import resource\n"
        "try:\n"
        "    resource.setrlimit(resource.RLIMIT_AS, (g.MEMORY_LIMIT_BYTES*2, g.MEMORY_LIMIT_BYTES*2))\n"
        "except (PermissionError, ValueError):\n"
        "    print(json.dumps({'guard':kind,'text':'limit change denied'})); sys.exit(0)\n"
        "print(json.dumps({'guard':kind,'text':'LIMIT FAILED'}))\n")
    assert _run_worker(p, tmp_path / "unused", timeout=4) == "limit change denied"


def test_linux_supervisor_death_terminates_worker(tmp_path: Path) -> None:
    if sys.platform != "linux":
        pytest.skip("Linux supervisor-death control")
    import select
    import signal
    import time

    marker = tmp_path / "orphan-pid.txt"
    p = _controlled_worker(tmp_path, f"pathlib.Path({str(marker)!r}).write_text(str(__import__('os').getpid()))\ntime.sleep(30)\n")
    root = Path(__file__).resolve().parents[1]
    code = ("import sys;sys.path.insert(0, " + repr(str(root)) + ");"
            "from pathlib import Path; from core.pdf_containment import _run_worker;"
            f"_run_worker(Path({str(p)!r}), Path({str(tmp_path / 'unused')!r}))")
    supervisor = subprocess.Popen([getattr(sys, "_base_executable", sys.executable), "-I", "-B", "-S", "-c", code],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    worker_fd: int | None = None
    try:
        deadline = time.monotonic() + 4
        while not marker.exists() or not marker.read_text():
            assert supervisor.poll() is None and time.monotonic() < deadline
            time.sleep(0.02)
        worker_fd = os.pidfd_open(int(marker.read_text()))
        supervisor.kill()
        supervisor.wait(timeout=2)
        poll = select.poll()
        poll.register(worker_fd, select.POLLIN)
        assert poll.poll(2000), "worker survived supervisor death"
    finally:
        if supervisor.poll() is None:
            supervisor.kill()
            supervisor.wait(timeout=2)
        if worker_fd is not None:
            try:
                signal.pidfd_send_signal(worker_fd, signal.SIGKILL)
            except ProcessLookupError:
                pass
            finally:
                os.close(worker_fd)
    test_guarded_benign_extraction(tmp_path)
