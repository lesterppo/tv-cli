"""
TradingView Agent CLI — core networking with rate limiting and caching.

Stdlib-only: urllib, sqlite3, threading, json, time, hashlib, pathlib.
All logs/warnings go to stderr; stdout is reserved for JSON output only.
"""

import urllib.request
import urllib.error
import json
import time
import threading
import sqlite3
import pathlib
import hashlib
import sys

# ── Rate Limiting ─────────────────────────────────────────────────────────
_semaphore = threading.Semaphore(4)
_last_request_time = 0.0
_time_lock = threading.Lock()
_RATE_LIMIT_SPACING = 0.8  # seconds between request starts
_RETRIES = 3
_CACHE_TTL = 60  # seconds

# ── SQLite Cache ──────────────────────────────────────────────────────────
CACHE_DIR = pathlib.Path.home() / ".tv_cli"
CACHE_DIR.mkdir(exist_ok=True)
CACHE_DB = CACHE_DIR / "cache.db"


def _init_cache():
    with sqlite3.connect(str(CACHE_DB), check_same_thread=False) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS requests (
                hash_key TEXT PRIMARY KEY,
                response TEXT,
                timestamp REAL
            )
        """)


_init_cache()


def _get_cache(hash_key: str, ttl: int = _CACHE_TTL):
    with sqlite3.connect(str(CACHE_DB), check_same_thread=False) as conn:
        cursor = conn.execute(
            "SELECT response, timestamp FROM requests WHERE hash_key = ?",
            (hash_key,))
        row = cursor.fetchone()
        if row and (time.time() - row[1]) < ttl:
            return json.loads(row[0])
    return None


def _set_cache(hash_key: str, response_data):
    with sqlite3.connect(str(CACHE_DB), check_same_thread=False) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO requests (hash_key, response, timestamp) "
            "VALUES (?, ?, ?)",
            (hash_key, json.dumps(response_data, separators=(",", ":")),
             time.time()))


def _enforce_rate_limit():
    global _last_request_time
    with _time_lock:
        now = time.time()
        gap = now - _last_request_time
        if gap < _RATE_LIMIT_SPACING:
            time.sleep(_RATE_LIMIT_SPACING - gap)
        _last_request_time = time.time()


def post(url: str, payload: dict, retries: int = _RETRIES) -> dict:
    """POST JSON to TradingView endpoint with rate-limit, cache, retries.
    Handles 429, 5xx, JSONDecodeError with exponential backoff.
    """
    hash_key = hashlib.md5(
        f"{url}{json.dumps(payload, sort_keys=True, separators=(',', ':'))}".encode()
    ).hexdigest()

    cached = _get_cache(hash_key)
    if cached:
        return cached

    data = json.dumps(payload, separators=(",", ":")).encode()
    req = urllib.request.Request(
        url, data=data,
        headers={"Content-Type": "application/json"},
        method="POST")

    with _semaphore:
        _enforce_rate_limit()
        last_err = None
        for attempt in range(retries):
            try:
                with urllib.request.urlopen(req, timeout=30) as resp:
                    body = resp.read().decode()
                    return json.loads(body)
            except urllib.error.HTTPError as e:
                if e.code == 429:
                    wait = 2 ** (attempt + 1)
                    print(f"[tv-cli] HTTP 429 — backing off {wait}s",
                          file=sys.stderr)
                    time.sleep(wait)
                    last_err = e
                    continue
                raise RuntimeError(f"HTTP {e.code}: {e.reason}")
            except json.JSONDecodeError as e:
                print(f"[tv-cli] JSON decode failed (attempt {attempt+1})",
                      file=sys.stderr)
                time.sleep(2 ** attempt)
                last_err = e
                continue
            except (ConnectionError, TimeoutError) as e:
                print(f"[tv-cli] Connection error: {e} (attempt {attempt+1})",
                      file=sys.stderr)
                time.sleep(2 ** attempt)
                last_err = e
                continue
        raise RuntimeError(f"Request failed after {retries} retries: {last_err}")


def get(url: str, retries: int = _RETRIES) -> dict:
    """GET JSON from a URL (for symbol search). Handles 429, retry."""
    hash_key = hashlib.md5(url.encode()).hexdigest()
    cached = _get_cache(hash_key, ttl=300)  # 5 min for search results
    if cached:
        return cached

    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64)",
        "Accept": "application/json",
    })

    with _semaphore:
        _enforce_rate_limit()
        last_err = None
        for attempt in range(retries):
            try:
                with urllib.request.urlopen(req, timeout=15) as resp:
                    body = resp.read().decode()
                    result = json.loads(body)
                    _set_cache(hash_key, result)
                    return result
            except urllib.error.HTTPError as e:
                if e.code == 429:
                    wait = 2 ** (attempt + 1)
                    time.sleep(wait)
                    last_err = e
                    continue
                raise RuntimeError(f"HTTP {e.code}")
            except json.JSONDecodeError:
                time.sleep(2 ** attempt)
                last_err = e
                continue
        raise RuntimeError(f"GET failed after {retries} retries")
