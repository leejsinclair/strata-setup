"""Shared by every command: settings, the project's state folder, the lock and the API call."""
import contextlib
import fcntl
import json
import os
import re
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

OUT_REL = "docs/.strata-review"


class StrataError(Exception):
    """Strata is off, too slow, or gave no usable answer."""


class Busy(StrataError):
    """Another job is using Strata."""


def url():
    return os.environ.get("STRATA_URL", "http://127.0.0.1:8080").rstrip("/")


def disabled():
    return bool(os.environ.get("STRATA_REVIEW_DISABLE"))


def git(root, *args):
    """stdout of a git command as bytes, or None when it fails."""
    p = subprocess.run(["git", "-C", str(root), *args], capture_output=True)
    return p.stdout if p.returncode == 0 else None


def project_root(start=None):
    start = Path(start or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()).resolve()
    top = git(start, "rev-parse", "--show-toplevel")
    return Path(top.decode().strip()) if top else start


def out_dir(root):
    """The report folder, created on first use and hidden from git without editing .gitignore."""
    d = Path(root) / OUT_REL
    if not d.is_dir():
        d.mkdir(parents=True)
        p = git(root, "rev-parse", "--git-path", "info/exclude")
        if p:
            f = Path(root) / p.decode().strip()
            f.parent.mkdir(parents=True, exist_ok=True)
            old = f.read_text() if f.exists() else ""
            if f"/{OUT_REL}/" not in old.splitlines():
                sep = "" if not old or old.endswith("\n") else "\n"
                f.write_text(f"{old}{sep}/{OUT_REL}/\n")
    return d


@contextlib.contextmanager
def lock(wait):
    """One job at a time on this computer: two at once would only slow each other down."""
    base = Path(os.environ.get("STRATA_LOCK_DIR") or os.environ.get("XDG_RUNTIME_DIR") or Path.home() / ".cache")
    with open(base / "strata-review.lock", "w") as f:
        end = time.monotonic() + wait
        while True:
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= end:
                    raise Busy("Strata is busy with another job") from None
                time.sleep(0.2)
        yield


def healthy():
    try:
        with urllib.request.urlopen(url() + "/health", timeout=3) as r:
            return r.status == 200
    except (OSError, ValueError):
        return False


def ask(system, user, max_tokens, timeout, think=False):
    """One answer from the model. Thinking finds more bugs; the short jobs go without it."""
    body = {
        "model": "strata", "temperature": 0, "max_tokens": max_tokens,
        "reasoning_effort": "low" if think else "none",
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
    }
    if think:
        body["reasoning_budget_tokens"] = max_tokens // 2
    req = urllib.request.Request(url() + "/v1/chat/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            text = json.load(r)["choices"][0]["message"]["content"]
    except TimeoutError:
        raise StrataError(f"no answer within {timeout} s") from None
    except urllib.error.URLError as e:
        raise StrataError(f"not reachable at {url()} ({e.reason})") from None
    except (OSError, ValueError, KeyError, IndexError, TypeError) as e:
        raise StrataError(f"unusable answer ({type(e).__name__})") from None
    if not text or text.startswith("[No answer"):
        raise StrataError("empty answer")
    return text.strip()


def clean(text):
    """One line without control characters, or text that could close the data block."""
    text = re.sub(r"[\x00-\x1f\x7f]+", " ", text)
    return re.sub(r"-{4} (BEGIN|END) [A-Z ]*DATA -{4}", "[marker removed]", text).strip()
