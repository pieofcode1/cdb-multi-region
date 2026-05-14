"""
Pretty-printing helpers and shared utilities for all demos.
"""

import time
import uuid
from datetime import datetime, timezone
from functools import wraps

from colorama import Fore, Style, init as colorama_init
from tabulate import tabulate

colorama_init(autoreset=True)

# ── Colour shortcuts ─────────────────────────────────────────────────────
HEADER = Fore.CYAN + Style.BRIGHT
OK = Fore.GREEN
WARN = Fore.YELLOW
ERR = Fore.RED
DIM = Fore.WHITE + Style.DIM
RESET = Style.RESET_ALL


def banner(title: str, width: int = 72):
    """Print a prominent section banner."""
    border = "═" * width
    print(f"\n{HEADER}{border}")
    print(f"  {title}")
    print(f"{border}{RESET}\n")


def sub_banner(title: str):
    """Print a smaller sub-section header."""
    print(f"\n{Fore.MAGENTA}── {title} ──{RESET}\n")


def success(msg: str):
    print(f"  {OK}✔ {msg}{RESET}")


def warn(msg: str):
    print(f"  {WARN}⚠ {msg}{RESET}")


def error(msg: str):
    print(f"  {ERR}✘ {msg}{RESET}")


def info(msg: str):
    print(f"  {DIM}ℹ {msg}{RESET}")


def print_table(headers: list[str], rows: list[list], fmt: str = "fancy_grid"):
    """Print a formatted table."""
    print(tabulate(rows, headers=headers, tablefmt=fmt))


def new_id() -> str:
    return str(uuid.uuid4())


def utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def measure_ms(func):
    """Decorator that returns (result, elapsed_ms)."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)
        elapsed = (time.perf_counter() - start) * 1000
        return result, elapsed
    return wrapper


def timed_call(callable_fn, *args, **kwargs):
    """Call *callable_fn* and return (result, elapsed_ms)."""
    start = time.perf_counter()
    result = callable_fn(*args, **kwargs)
    elapsed = (time.perf_counter() - start) * 1000
    return result, elapsed
