"""SSRF rows for control characters in a link (task T4.10, decision D87).

A valid URL never contains a raw ASCII control character, so a link with one is refused, for
the pasted link and for every redirect, before any DNS lookup. No sockets: names are answered
by the fake resolver, hops by a fake sender (socket guard in conftest.py). The same rule over
a real connection is tested in tests/unit/test_fetch.py.
"""

import pytest

from app.api.validation import InputError, check_submission
from app.core.config import Settings
from app.engine.fetcher.pinned import build_pinned_request, new_client, tls_context
from app.engine.fetcher.redirects import HopResponse, RedirectOutcome, follow_redirects
from app.engine.fetcher.targets import Target, TargetRejected, check_target, has_control_character
from app.engine.router.router import clean_url
from app.orchestrator.executor import InProcessExecutor, RawScanReport
from tests.ssrf.fakes import FakeResolver

START = "https://files.example/start"
ALL_CONTROL_CHARACTERS = [chr(code) for code in (*range(0x20), 0x7F)]
CHARACTERS = ["\x00", "\x01", "\x07", "\x7f", "\t", "\n", "\r"]
PLACES = {
    "path": "http://example.com/a{}b.pdf",
    "query": "http://example.com/a.pdf?x=1{}2",
    "host": "http://exam{}ple.com/a.pdf",
}
IN_EVERY_PLACE = [url.format(char) for char in CHARACTERS for url in PLACES.values()]


async def scan_codes(raw: str, resolver: FakeResolver) -> list[str]:
    """The reason codes of a whole scan: the API's input check, then the real executor."""
    submitted = check_submission(raw, Settings().max_url_length)
    report = await InProcessExecutor(Settings(), resolver).run(submitted)
    return [finding.code for finding in RawScanReport.model_validate(report).findings]


async def follow(location: str, resolver: FakeResolver) -> tuple[RedirectOutcome, list[str]]:
    """START answers with a redirect to `location`. Returns the outcome and what was contacted."""
    sent: list[str] = []

    async def send(target: Target) -> HopResponse:
        sent.append(target.url)
        return HopResponse(302, (location,)) if target.url == START else HopResponse(200)

    return await follow_redirects(START, Settings(), resolver, send), sent


async def assert_redirect_refused(location: str, resolver: FakeResolver) -> None:
    outcome, sent = await follow(location, resolver)
    assert outcome.stop is not None and outcome.stop.code == "REDIR_BAD_TARGET"
    assert sent == [START], "the redirect target was contacted"
    assert resolver.calls == ["files.example"], "the redirect target was looked up"
    assert outcome.final_target is None


# --- the rule itself ----------------------------------------------------------------------


def test_the_rule_covers_exactly_the_33_ascii_control_characters() -> None:
    assert len(ALL_CONTROL_CHARACTERS) == 33
    matched = [chr(code) for code in range(0x110000) if has_control_character(chr(code))]
    assert matched == ALL_CONTROL_CHARACTERS


@pytest.mark.asyncio
@pytest.mark.parametrize("char", ALL_CONTROL_CHARACTERS, ids=repr)
async def test_every_control_character_in_a_path_is_refused(
    char: str, resolver: FakeResolver
) -> None:
    link = f"http://example.com/a{char}b.pdf"
    assert await scan_codes(link, resolver) == ["URL_INVALID"]
    assert resolver.calls == []
    await assert_redirect_refused(link, resolver)


# --- A. the submitted link ------------------------------------------------------------------


@pytest.mark.parametrize(
    "url",
    [
        *IN_EVERY_PLACE,
        "http://example.com/a.pdf#x\x01y",
        "http://example.com/a.pdf#x\ny",
        "http://127.0.0\n.1/",
    ],
    ids=repr,
)
def test_check_target_refuses_before_dns(url: str, resolver: FakeResolver) -> None:
    with pytest.raises(TargetRejected) as caught:
        check_target(url, Settings(), resolver)
    assert caught.value.code == "URL_INVALID"
    assert resolver.calls == []


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "raw",
    [
        # urlsplit() silently removes tab, \n and \r, so the cleaning step must not hide them
        "http://example.com/a\tb.pdf",
        "http://example.com/a\nb.pdf",
        "http://example.com/a\rb.pdf",
        "http://example.com/a\x01b.pdf",
        # str.strip() would remove \x1f, \x0b and \x0c at the edges
        "\x1fhttp://example.com/a.pdf",
        "http://example.com/a.pdf\x1f",
        "http://example.com/a.pdf\x0b",
        "\x0chttp://example.com/a.pdf",
        '"\x1fhttp://example.com/a.pdf"',
        # never reported as another kind of link either
        "magnet:?xt=urn:btih:\x01abc",
        "http://example.com/a\x01b.torrent",
    ],
    ids=repr,
)
async def test_a_whole_scan_refuses_the_link(raw: str, resolver: FakeResolver) -> None:
    assert await scan_codes(raw, resolver) == ["URL_INVALID"]
    assert resolver.calls == []


# --- B. a redirect --------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "location",
    [
        *IN_EVERY_PLACE,
        "/a\x01b.pdf",  # relative
        "\x01http://example.com/a.pdf",
        "http://example.com/a.pdf#x\x01y",
        "/\t/127.0.0.1/",  # becomes //127.0.0.1/ once the tab is removed
        "\x1fhttp://example.com/a.pdf",
        "http://example.com/a.pdf\x1f",
        "\x1f",  # not a blank Location
    ],
    ids=repr,
)
async def test_a_redirect_is_refused_before_dns(location: str, resolver: FakeResolver) -> None:
    await assert_redirect_refused(location, resolver)


# --- C. what must keep working ----------------------------------------------------------------


@pytest.mark.parametrize(
    ("path", "sent"),
    [
        *[
            (path.format(code), path.format(code).encode())
            for code in ("%00", "%01", "%0A", "%0D%0A", "%7F")
            for path in ("/a{}b.pdf", "/a.pdf?x=1{}2")
        ],
        ("/a\x85b.pdf", b"/a%C2%85b.pdf"),  # not ASCII, so httpx percent-encodes it
    ],
    ids=repr,
)
def test_encoded_characters_are_accepted_and_sent_encoded(
    path: str, sent: bytes, resolver: FakeResolver
) -> None:
    settings = Settings()
    target = check_target(clean_url(f"http://example.com{path}"), settings, resolver)
    client = new_client(settings, tls_context(settings))
    assert build_pinned_request(client, target, "GET", {}).url.raw_path == sent


@pytest.mark.asyncio
async def test_a_redirect_to_an_encoded_path_is_followed(resolver: FakeResolver) -> None:
    outcome, sent = await follow("http://example.com/a%0Ab.pdf", resolver)
    assert outcome.stop is None
    assert sent == [START, "http://example.com/a%0Ab.pdf"]


@pytest.mark.asyncio
@pytest.mark.parametrize("code", ["%00", "%0A"])
async def test_an_encoded_character_in_the_host_is_refused(
    code: str, resolver: FakeResolver
) -> None:
    link = f"http://exam{code}ple.com/a.pdf"
    assert await scan_codes(link, resolver) == ["URL_INVALID"]
    assert resolver.calls == []
    await assert_redirect_refused(link, resolver)


@pytest.mark.asyncio
@pytest.mark.parametrize("edge", [" ", "\t", "\n", "\r", "\r\n \t"], ids=repr)
async def test_space_tab_and_line_breaks_around_a_link_are_trimmed(
    edge: str, resolver: FakeResolver
) -> None:
    link = "http://example.com/a.pdf"
    assert clean_url(check_submission(f"{edge}{link}{edge}", 2048)) == link
    assert clean_url(f'"{edge}{link}{edge}"') == link
    _, sent = await follow(f"{edge}{link}{edge}", resolver)
    assert sent == [START, link]


def test_two_links_on_two_lines_are_still_reported_as_two() -> None:
    with pytest.raises(InputError) as caught:
        check_submission("https://a.example/x\nhttps://b.example/y", 2048)
    assert caught.value.code == "URL_MULTIPLE"
