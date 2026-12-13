"""Hard-bounded symbolic worker processes with OS-level memory/CPU guards."""

from __future__ import annotations

import math
import multiprocessing as mp
import os
import threading
import time
from collections.abc import Callable
from multiprocessing.connection import Connection
from typing import Any

WORKER_MEMORY_MB = 512
MAX_CONCURRENT_WORKERS = 1
_WORKER_SLOTS = threading.BoundedSemaphore(MAX_CONCURRENT_WORKERS)
_WINDOWS_JOB_MEMORY = 0x100
_WINDOWS_JOB_PROCESS_TIME = 0x2
_WINDOWS_JOB_KILL_ON_CLOSE = 0x2000


class CalculationTimeout(TimeoutError):
    """Raised after the isolated calculation process is stopped at its deadline."""


class WorkerResourceError(RuntimeError):
    """Raised when required process resource limits cannot be established."""


class WorkerCapacityError(WorkerResourceError):
    """Raised when the bounded symbolic worker slot is occupied."""


class WorkerFailure(RuntimeError):
    """Raised when an isolated worker exits without a usable result."""


def _set_posix_limits(timeout: float, memory_mb: int) -> None:
    if os.name == "nt":
        return
    import resource

    cpu_seconds = max(1, math.ceil(timeout))
    resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds + 1))
    memory_bytes = memory_mb * 1024 * 1024
    resource.setrlimit(resource.RLIMIT_AS, (memory_bytes, memory_bytes))


def _worker_entry(
    sender: Connection,
    start_gate: Any,
    call: Callable[..., Any],
    args: tuple[Any, ...],
    timeout: float,
    memory_mb: int,
) -> None:
    """Wait until the parent installs OS limits, then execute one pure operation."""
    start_gate.wait()
    try:
        _set_posix_limits(timeout, memory_mb)
        result = call(*args)
        sender.send(("ok", result))
    except (
        ArithmeticError,
        MemoryError,
        NotImplementedError,
        RecursionError,
        TypeError,
        ValueError,
    ) as exc:
        try:
            sender.send(("error", type(exc).__name__, str(exc)[:500]))
        except (BrokenPipeError, EOFError, OSError):
            pass
    finally:
        sender.close()


def _attach_windows_job(process: mp.Process, timeout: float, memory_mb: int):
    """Assign a spawned worker to a kill-on-close Job Object with hard limits."""
    import ctypes
    from ctypes import wintypes

    class BasicLimitInformation(ctypes.Structure):
        _fields_ = [
            ("PerProcessUserTimeLimit", ctypes.c_longlong),
            ("PerJobUserTimeLimit", ctypes.c_longlong),
            ("LimitFlags", wintypes.DWORD),
            ("MinimumWorkingSetSize", ctypes.c_size_t),
            ("MaximumWorkingSetSize", ctypes.c_size_t),
            ("ActiveProcessLimit", wintypes.DWORD),
            ("Affinity", ctypes.c_size_t),
            ("PriorityClass", wintypes.DWORD),
            ("SchedulingClass", wintypes.DWORD),
        ]

    class IoCounters(ctypes.Structure):
        _fields_ = [
            (name, ctypes.c_ulonglong)
            for name in (
                "ReadOperationCount",
                "WriteOperationCount",
                "OtherOperationCount",
                "ReadTransferCount",
                "WriteTransferCount",
                "OtherTransferCount",
            )
        ]

    class ExtendedLimitInformation(ctypes.Structure):
        _fields_ = [
            ("BasicLimitInformation", BasicLimitInformation),
            ("IoInfo", IoCounters),
            ("ProcessMemoryLimit", ctypes.c_size_t),
            ("JobMemoryLimit", ctypes.c_size_t),
            ("PeakProcessMemoryUsed", ctypes.c_size_t),
            ("PeakJobMemoryUsed", ctypes.c_size_t),
        ]

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateJobObjectW.argtypes = [wintypes.LPVOID, wintypes.LPCWSTR]
    kernel32.CreateJobObjectW.restype = wintypes.HANDLE
    kernel32.SetInformationJobObject.argtypes = [
        wintypes.HANDLE,
        ctypes.c_int,
        wintypes.LPVOID,
        wintypes.DWORD,
    ]
    kernel32.SetInformationJobObject.restype = wintypes.BOOL
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    kernel32.AssignProcessToJobObject.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL

    job = kernel32.CreateJobObjectW(None, None)
    if not job:
        raise WorkerResourceError("Could not create a Windows Job Object for the math worker.")
    process_handle = None
    try:
        limits = ExtendedLimitInformation()
        basic = limits.BasicLimitInformation
        basic.LimitFlags = (
            _WINDOWS_JOB_MEMORY | _WINDOWS_JOB_PROCESS_TIME | _WINDOWS_JOB_KILL_ON_CLOSE
        )
        basic.PerProcessUserTimeLimit = int(max(1.0, timeout * 2) * 10_000_000)
        limits.ProcessMemoryLimit = memory_mb * 1024 * 1024
        if not kernel32.SetInformationJobObject(
            job, 9, ctypes.byref(limits), ctypes.sizeof(limits)
        ):
            raise WorkerResourceError("Could not apply Windows math-worker CPU/memory limits.")
        process_handle = kernel32.OpenProcess(0x0100 | 0x0001, False, process.pid)
        if not process_handle or not kernel32.AssignProcessToJobObject(job, process_handle):
            raise WorkerResourceError("Could not assign the math worker to its bounded Job Object.")
        return job, kernel32, process_handle
    except BaseException:
        if process_handle:
            kernel32.CloseHandle(process_handle)
        kernel32.CloseHandle(job)
        raise


def _stop(process: mp.Process) -> None:
    if process.is_alive():
        process.terminate()
        process.join(timeout=0.25)
    if process.is_alive() and hasattr(process, "kill"):
        process.kill()
        process.join(timeout=0.25)


def _run_isolated_once(
    call: Callable[..., Any],
    args: tuple[Any, ...] = (),
    *,
    timeout: float = 3.0,
    memory_mb: int = WORKER_MEMORY_MB,
) -> Any:
    """Run a picklable math function in a killable, memory-bounded child process."""
    if timeout <= 0 or not 32 <= memory_mb <= 4096:
        raise WorkerResourceError("Invalid math-worker time or memory limit.")
    deadline = time.monotonic() + timeout
    context = mp.get_context("spawn")
    receiver, sender = context.Pipe(duplex=False)
    start_gate = context.Event()
    process = context.Process(
        target=_worker_entry,
        args=(sender, start_gate, call, args, timeout, memory_mb),
        name="mathmentor-symbolic-worker",
        daemon=True,
    )
    job_handle = None
    process_handle = None
    job_kernel = None
    try:
        process.start()
        sender.close()
        if os.name == "nt":
            job_handle, job_kernel, process_handle = _attach_windows_job(
                process, timeout, memory_mb
            )
        start_gate.set()
        remaining = max(0, deadline - time.monotonic())
        if not receiver.poll(remaining):
            _stop(process)
            raise CalculationTimeout("Symbolic computation exceeded its hard worker deadline.")
        try:
            message = receiver.recv()
        except EOFError as exc:
            process.join(timeout=0.25)
            raise WorkerFailure("The isolated symbolic worker exited without a result.") from exc
        process.join(timeout=0.25)
        if message[0] == "ok":
            return message[1]
        _tag, error_name, error_text = message
        if error_name in {"ExpressionError", "ValueError", "ZeroDivisionError"}:
            raise ValueError(error_text)
        raise WorkerFailure(f"Symbolic worker raised {error_name}: {error_text}")
    except BaseException:
        _stop(process)
        raise
    finally:
        start_gate.set()
        receiver.close()
        try:
            sender.close()
        except OSError:
            pass
        if process.is_alive():
            _stop(process)
        if process_handle and job_kernel:
            job_kernel.CloseHandle(process_handle)
        if job_handle and job_kernel:
            # KILL_ON_JOB_CLOSE is a final guarantee against a surviving child.
            job_kernel.CloseHandle(job_handle)
        if process.is_alive():
            _stop(process)
        if process.pid is not None:
            process.close()


def run_isolated(
    call: Callable[..., Any],
    args: tuple[Any, ...] = (),
    *,
    timeout: float = 3.0,
    memory_mb: int = WORKER_MEMORY_MB,
) -> Any:
    """Run one bounded worker, allowing only a brief wait for capacity."""
    wait_for_slot = min(0.1, max(0.0, timeout))
    if not _WORKER_SLOTS.acquire(timeout=wait_for_slot):
        raise WorkerCapacityError("The symbolic worker is busy. Please retry shortly.")
    try:
        return _run_isolated_once(call, args, timeout=timeout, memory_mb=memory_mb)
    finally:
        _WORKER_SLOTS.release()
