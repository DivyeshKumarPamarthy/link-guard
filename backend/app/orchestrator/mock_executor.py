"""MockExecutor: a fake scanner that always reports the same disguised program (task T0.7).

It lets the web app and the API be worked on without the real engine, and it never touches
the network. It returns the same raw report as the real executor (`RawScanReport` in
`executor.py`), so the scorer decides the verdict here too (D88).
"""

import asyncio
from typing import Protocol

from pydantic import JsonValue

ExecutorOutput = dict[str, JsonValue]


class Executor(Protocol):
    """Runs one scan and returns a raw report (`RawScanReport`) as plain JSON data: what was
    found and what was read, never a verdict."""

    async def run(self, url: str) -> ExecutorOutput: ...


# The spec §2 example: a .mp4 that is really a Windows executable, behind one redirect.
MOCK_REPORT: ExecutorOutput = {
    "final_url": "https://files.example/movie.mp4",
    "display_host": "files.example",
    "punycode_host": "files.example",
    "link_type": "shortened",
    "findings": [
        {
            "code": "TYPE_MISMATCH_EXEC",
            "evidence": {
                "claimed_ext": "mp4",
                "detected": "pe-executable",
                "detected_label": "Windows executable",
            },
        },
        {"code": "REDIR_CROSS_DOMAIN", "evidence": {"final_host": "files.example"}},
    ],
    "read": {
        "bytes_read": 48213,
        "total_size": 48213,
        "range_supported": True,
        "ended": "complete",
    },
    "file": {
        "claimed_name": "movie.mp4",
        "name_source": "content-disposition",
        "content_type": "video/mp4",
        "detected_type": "pe-executable",
        "detected_label": "Windows executable",
        "family": "executable",
        "detection_confidence": "certain",
        "first_bytes_hex": "4d5a90000300000004000000ffff0000",
        "signature": {"offset": 0, "length": 2, "name": "MZ (Windows executable)"},
    },
    "redirects": [
        {"url": "https://short.example/abc", "status": 302, "address_class": "public"},
        {"url": "https://files.example/movie.mp4", "status": 200, "address_class": "public"},
    ],
}


class MockExecutor:
    def __init__(self, delay_ms: int) -> None:
        self.delay_ms = delay_ms

    async def run(self, url: str) -> ExecutorOutput:
        """Wait `delay_ms` (so clients really have to poll), then return the fixed report."""
        await asyncio.sleep(self.delay_ms / 1000)
        return {**MOCK_REPORT, "normalized_url": url, "timings_ms": {"total": self.delay_ms}}
