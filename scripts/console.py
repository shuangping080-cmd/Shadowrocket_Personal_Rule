"""Small, dependency-free console helpers."""
import warnings
from contextlib import contextmanager


def heading(title):
    print("\n" + "=" * 56)
    print("  " + title)
    print("=" * 56, flush=True)


def status(kind, message):
    print(f"[{kind}] {message}", flush=True)


@contextmanager
def readable_warnings():
    with warnings.catch_warnings():
        original = warnings.showwarning
        def display(message, category, filename, lineno, file=None, line=None):
            if category is RuntimeWarning and "partial/unproven logical overlaps" in str(message):
                detail = str(message).replace("; ", "\n  ")
                status("WARN", detail)
            else:
                original(message, category, filename, lineno, file, line)
        warnings.showwarning = display
        warnings.filterwarnings("once", category=RuntimeWarning)
        yield
