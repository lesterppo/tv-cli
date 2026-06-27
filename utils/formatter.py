"""
TradingView Agent CLI — output formatting utilities.

AI-agent-native: default output is a ~20-token JSON pointer.
Use -o to write full data to file, --json for inline output.
"""

import json
import sys
import pathlib
from typing import Any


def format_pointer(filepath: str, data: dict) -> str:
    """Return a minimal JSON pointer: file path + record count + size hint."""
    count = data.get("totalCount", len(data.get("data", [])))
    path = str(pathlib.Path(filepath).resolve())
    return json.dumps({"f": path, "n": count, "s": len(json.dumps(data))})


def format_inline(data: dict) -> str:
    """Minified JSON inline — for small responses only."""
    return json.dumps(data, separators=(",", ":"))


def format_compact(data: dict, columns: list = None) -> str:
    """Ultra-compact text: one line per symbol like 'AAPL:283.78,+3.1%,261M'.
    Falls back to minified JSON if parsing fails."""
    try:
        rows = data.get("data", [])
        if not rows:
            return json.dumps({"n": 0})
        lines = []
        for row in rows:
            sym = row.get("s", "?")
            vals = row.get("d", [])
            # Format values compactly
            parts = []
            for v in vals:
                if v is None:
                    parts.append("-")
                elif isinstance(v, float):
                    if abs(v) >= 1e9:
                        parts.append(f"{v/1e9:.1f}B")
                    elif abs(v) >= 1e6:
                        parts.append(f"{v/1e6:.1f}M")
                    elif abs(v) >= 1000:
                        parts.append(f"{v:.0f}")
                    elif abs(v) >= 1.0:
                        parts.append(f"{v:.2f}")
                    else:
                        # Crypto/sub-dollar: preserve more precision
                        parts.append(f"{v:.4f}")
                else:
                    parts.append(str(v))
            lines.append(f"{sym}|{'|'.join(parts)}")
        return "\n".join(lines)
    except Exception:
        return json.dumps(data, separators=(",", ":"))


def error_out(msg: str) -> str:
    """Token-efficient error output."""
    return json.dumps({"e": msg})


def handle_output(data: dict, outfile: str = None,
                  inline: bool = False, compact: bool = False) -> str:
    """Route output to file, inline, or compact based on flags."""
    if outfile:
        path = pathlib.Path(outfile).resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w") as f:
            json.dump(data, f, indent=2)
        return format_pointer(outfile, data)
    elif inline:
        return format_inline(data)
    elif compact:
        return format_compact(data)
    else:
        # Default: compact format
        return format_compact(data)
