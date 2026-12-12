"""``survey-fetch <project> [--network] [--limit N]`` and ``survey-fetch <project> --scan`` (contract 4.4, 5.4,
13.10; design note ``docs/design/survey-fetch-receipts.design-note.md``, ruled 2026-12-12, and @security's conditions
SN-1 to SN-14): fetch the page of each evidence row that cites a fetch receipt and has none, look for the quotation,
and write the receipt that ``survey-quotecheck`` reads.

This is the only survey module that imports ``http.client``, ``socket``, ``ssl`` or ``urllib``, and the only one
that reads the clock (SN-1; rule 1.5's named exemption, operator ruling 2026-12-12): a receipt's ``fetched_at`` is a
fact about the fetch, and the limits below are deadlines.

- **Opt-in** (SN-1). Without ``--network`` the command is a dry run: it prints what it would fetch, opens no
  connection, writes nothing and exits 0.
- **What is fetched** (SN-8). Only the ``url`` of an evidence row with a quotation whose ``locator`` is not a
  text-store locus (5.4), and whose receipt is not in ``evidence.receipts``. Never a URL from the command line or
  from fetched content, except a same-host ``Location`` header; the tool never edits a URL. The one URL it makes is
  a host's ``/robots.txt`` (SN-14).
- **Hosts** (SN-4). Only hosts on the allow-list file ``fetch_hosts`` names (a version 2 field, 13.10), compared
  exactly after lower-casing and IDNA. Gate S0 covers the file, and the command refuses unless S0 is ``CLEARED``,
  whatever its ``enforce`` and in a ``legacy`` study too; the bytes read must be the bytes S0 cleared.
- **The connection** (SN-2, SN-3, SN-6). ``https`` and port 443 only, no userinfo, no IP-literal host. The host is
  resolved once per run; every address must be global unicast; the connection goes to the checked address, the host
  name kept for SNI and ``Host``. TLS through ``ssl.create_default_context()``, host name checked, TLS 1.2 or later;
  no option turns it off. ``http.client`` directly: no proxy, cookie, ``Authorization``, ``.netrc``, client
  certificate or ``Referer``; a fixed generic ``User-Agent``.
- **Redirects** (SN-5). Same scheme, host and port only, at most 5, each hop checked again. Any other is not followed:
  the receipt says ``redirect-refused`` and its ``final_url`` is the stripped target.
- **Limits** (SN-7). Connect 10 s; 30 s wall-clock per URL across every hop and read; the body streamed and abandoned
  past 5 MiB whatever ``Content-Length`` says; ``Accept-Encoding: identity`` and any other ``Content-Encoding``
  refused; ``--limit`` rows a run (default 50, at most 500), each robots.txt fetch counting as one; one request at a
  time, at least 1 s apart per host.
- **robots.txt** (SN-14), fetched under the same guards: 4xx means allowed, 5xx, a timeout or any failure refused.
- **Content** (SN-9). ``text/html`` and ``text/plain`` only; anything else is ``not-text``, never read or parsed.
  HTML text through the standard library's ``html.parser``; decoding with ``errors="replace"``.
- **Receipts** (SN-10, SN-11, SN-12). The thirteen fields of 4.4, no machine detail; ``reason`` from a closed list;
  ``final_url`` stripped of userinfo, query and fragment and length-capped; ``context`` the only fetched text kept.
  A new file only, named by its validated 24-hex id, in a folder reached from the repository root without a
  symbolic link, created ``O_EXCL|O_NOFOLLOW`` and put in place atomically; nothing is overwritten or deleted. No
  page is cached (ruling Q8a); no archive copy is asked for (Q6a). ``found`` uses rule 1.10's fold only.
- **Output** (SN-12). Host and path only, never a query string, a header or exception text.
- **The scan** (SN-10). Every receipt written is scanned for the S-1, S-8 and S-5 patterns; a match is reported by
  class (never the text) and the run exits 1. ``--scan`` scans every receipt in the folder, offline.

Exit 0 when the run did what it says (a dry run; a fetch whose pages failed is still recorded), 1 on a refusal or a
scan finding, 2 on a usage error.
"""
from __future__ import annotations

import codecs
import datetime
import html.parser
import http.client
import ipaddress
import json
import os
import re
import secrets
import socket
import ssl
import stat
import sys
import time
import urllib.parse
import urllib.robotparser
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

from survey_core import (  # noqa: E402
    DEFAULT_ROOT, MAX_JSON_BYTES, Finding, SurveyUsageError, fold, print_findings, q, read_capped, reason, safe,
    sha256_bytes, symlink_components, usage_exit,
)
from survey_evidence import COLUMNS as EVIDENCE_COLUMNS, RECEIPT_KEYS, cites_receipt, receipt_id  # noqa: E402
from survey_gates import CLEARED, cleared_bytes, gate_status  # noqa: E402
from survey_ledger import check_ledger  # noqa: E402
from survey_provenance import MAX_INPUT_BYTES  # noqa: E402
from survey_quotecheck import folded_with_map  # noqa: E402
from survey_spec import load_study  # noqa: E402
from survey_tables import rows_from_bytes  # noqa: E402

PROG = "survey_fetch.py"
FETCH_HOSTS = "/fetch_hosts"
GATE = "S0"

#: SN-6: one fixed, generic User-Agent; robots.txt is matched against its product token.
USER_AGENT = "survey-fetch/1"
ROBOTS_AGENT = "survey-fetch"
#: SN-7's numbers (the design note's proposals, ruled with SN-7).
CONNECT_TIMEOUT = 10.0
DEADLINE = 30.0
MAX_BODY = 5 * 1024 * 1024
MAX_REDIRECTS = 5
LIMIT_DEFAULT, LIMIT_MAX = 50, 500
HOST_GAP = 1.0
_CHUNK = 64 * 1024
#: 4.4: "at most about 100 characters each side of the quote".
CONTEXT_MARGIN = 100
#: Not ruled; the tool's choices: the longest stored URL (SN-12's cap), the longest URL taken from a row at all, the
#: longest path shown on standard output.
MAX_STORED_URL = 2048
MAX_URL = 8192
MAX_SHOWN = 200
TEXT_TYPES = ("text/html", "text/plain")
NOT_TEXT = "not-text"
#: The closed list of a receipt's ``reason`` (design note, section 2; SN-12).
REASONS = ("ok", "not-found", "http-error", "too-large", "not-text", "encoding-refused", "host-refused",
           "address-refused", "redirect-refused", "timeout", "tls-error", "robots-refused")
RID = re.compile(r"[0-9a-f]{24}")
_HOST_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
_NUMERIC_LABEL = re.compile(r"(?:0x[0-9a-f]*|[0-9]+)")
_URL_CHARS = re.compile(r"[\x21-\x7e]+")
REDIRECTS = (301, 302, 303, 307, 308)


class Refused(Exception):
    """A fetch that stopped: *why* is one word of :data:`REASONS`; *status* the HTTP status (0 with no response);
    *final_url* the URL to record (stripped), where it is not the row's own."""

    def __init__(self, why: str, status: int = 0, final_url: str | None = None):
        assert why in REASONS, why
        super().__init__(why)
        self.why, self.status, self.final_url = why, status, final_url


# --------------------------------------------------------------------------- URLs and hosts (SN-2, SN-4, SN-8, SN-12)
def normalise_host(host: str) -> str:
    """The host as the allow-list compares it: lower-cased and IDNA-encoded, exactly (SN-4). Raises ValueError for
    anything that is not a DNS name: empty, a trailing dot, a wildcard, a bad label, or an IP literal in any form."""
    if not isinstance(host, str) or host == "" or host.endswith(".") or "*" in host:
        raise ValueError("not a host name")
    try:
        ascii_host = host.lower().encode("idna").decode("ascii").lower()
    except UnicodeError as exc:
        raise ValueError("not a host name") from exc
    labels = ascii_host.split(".")
    if len(ascii_host) > 253 or not all(_HOST_LABEL.fullmatch(lb) for lb in labels):
        raise ValueError("not a host name")
    if _NUMERIC_LABEL.fullmatch(labels[-1]):  # 127.1, 0x7f.1, 2130706433: an address written as a name
        raise ValueError("an IP literal")
    return ascii_host


@dataclass(frozen=True)
class Target:
    host: str  # normalised
    target: str  # the request target: the URL's path and query, as written
    path: str  # the path, for display


def check_url(url: str) -> Target:
    """The URL's host and request target, or ValueError (SN-2): ``https``, port 443 (or none), no userinfo, an
    allow-list-comparable host that is not an IP literal, printable ASCII only (the tool never edits a URL, so it does
    not percent-encode one either)."""
    if not isinstance(url, str) or len(url) > MAX_URL or not _URL_CHARS.fullmatch(url):
        raise ValueError("not printable ASCII")
    parts = urllib.parse.urlsplit(url)
    if parts.scheme.lower() != "https":
        raise ValueError("not https")
    if "@" in parts.netloc or parts.username is not None or parts.password is not None:
        raise ValueError("userinfo")
    if parts.netloc.startswith("["):
        raise ValueError("an IP literal")
    try:
        port = parts.port
    except ValueError as exc:
        raise ValueError("a bad port") from exc
    if port not in (None, 443):
        raise ValueError("not port 443")
    host = normalise_host(parts.hostname or "")
    try:
        ipaddress.ip_address(parts.hostname or "")
    except ValueError:
        pass
    else:
        raise ValueError("an IP literal")
    path = parts.path or "/"
    return Target(host, path + (f"?{parts.query}" if parts.query else ""), path)


def strip_url(url: str) -> str:
    """A URL as a receipt or a line may show it (SN-12): scheme, host, port and path; never userinfo, query or
    fragment; printable ASCII; at most :data:`MAX_STORED_URL` characters."""
    try:
        parts = urllib.parse.urlsplit(url[:MAX_URL])
        host = parts.hostname or ""
        port = parts.port
    except ValueError:
        return ""
    netloc = host + (f":{port}" if port not in (None, 443) else "")
    path = urllib.parse.quote(parts.path, safe="/%:@!$&'()*+,;=-._~")
    return f"{parts.scheme.lower()}://{netloc}{path}"[:MAX_STORED_URL]


def shown(url: str) -> str:
    """Host and path, for standard output (SN-12)."""
    try:
        parts = urllib.parse.urlsplit(url[:MAX_URL])
        host = parts.hostname or ""
    except ValueError:
        return "(unreadable url)"
    path = urllib.parse.quote(parts.path, safe="/%:@!$&'()*+,;=-._~")
    return safe(f"{host}{path}")[:MAX_SHOWN]


# --------------------------------------------------------------------------- addresses (SN-3)
_DENIED = tuple(ipaddress.ip_network(n) for n in (
    "0.0.0.0/8", "10.0.0.0/8", "100.64.0.0/10", "127.0.0.0/8", "169.254.0.0/16", "172.16.0.0/12", "192.0.0.0/24",
    "192.0.2.0/24", "192.88.99.0/24", "192.168.0.0/16", "198.18.0.0/15", "198.51.100.0/24", "203.0.113.0/24",
    "224.0.0.0/4", "240.0.0.0/4",
    "::/96", "::ffff:0:0/96", "64:ff9b::/96", "64:ff9b:1::/48", "100::/64", "2001::/32", "2001:db8::/32",
    "2002::/16", "fc00::/7", "fe80::/10", "fec0::/10", "ff00::/8",
))


def address_ok(address: str) -> bool:
    """Whether *address* is global unicast (SN-3): loopback, RFC 1918, 100.64/10, 169.254/16 (the metadata address
    among them), 0/8, ``::``, fc00::/7, fe80::/10, multicast, documentation ranges and the IPv4-mapped, IPv4-compatible,
    6to4, Teredo and NAT64 forms are refused, as is anything that does not parse."""
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return False
    if ip.version == 6 and ip.scope_id:
        return False
    if any(ip.version == n.version and ip in n for n in _DENIED):
        return False
    return ip.is_global and not ip.is_multicast


def system_resolver(host: str) -> list:
    """Every address the system resolves *host* to, for port 443 over TCP. Called once per host per run."""
    infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM, proto=socket.IPPROTO_TCP)
    return list(dict.fromkeys(info[4][0] for info in infos))


# --------------------------------------------------------------------------- the connection (SN-2, SN-3, SN-6)
def tls_context() -> ssl.SSLContext:
    """``ssl.create_default_context()``: certificates and the host name checked; TLS 1.2 or later (SN-2)."""
    ctx = ssl.create_default_context()
    ctx.check_hostname = True
    ctx.verify_mode = ssl.CERT_REQUIRED
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    return ctx


class PinnedHTTPSConnection(http.client.HTTPSConnection):
    """An HTTPS connection to one checked address, with the host name kept for SNI and ``Host`` (SN-3): ``connect``
    never resolves the name."""

    def __init__(self, host: str, address: str, connect_timeout: float):
        super().__init__(host, 443, timeout=connect_timeout, context=tls_context())
        self._address = address

    def connect(self):
        sock = socket.create_connection((self._address, 443), self.timeout)
        try:
            self.sock = self._context.wrap_socket(sock, server_hostname=self.host)
        except BaseException:
            sock.close()
            raise


class _Response:
    """What the fetch loop reads: ``status``, ``header(name)``, ``read(n, timeout)``, ``close()``."""

    def __init__(self, conn, resp):
        self._conn, self._resp, self.status = conn, resp, resp.status

    def header(self, name: str):
        return self._resp.getheader(name)

    def read(self, n: int, timeout: float) -> bytes:
        if self._conn.sock is not None:
            self._conn.sock.settimeout(max(timeout, 0.001))
        return self._resp.read1(n)

    def close(self):
        self._resp.close()
        self._conn.close()


def https_opener(host: str, address: str, target: str, headers: list, connect_timeout: float):
    """Send one GET over a pinned connection; return the response with its headers read. Raises as the socket, TLS
    and http.client layers do; the caller maps every exception to one word."""
    conn = PinnedHTTPSConnection(host, address, connect_timeout)
    try:
        conn.putrequest("GET", target, skip_accept_encoding=True)  # Host comes from the name, never the address
        for name, value in headers:
            conn.putheader(name, value)
        conn.endheaders()
        return _Response(conn, conn.getresponse())
    except BaseException:
        conn.close()
        raise


def request_headers() -> list:
    """Every header sent besides ``Host`` (SN-6, SN-7): no cookie, Authorization or Referer."""
    return [("User-Agent", USER_AGENT), ("Accept", "text/html, text/plain"), ("Accept-Encoding", "identity"),
            ("Connection", "close")]


def failure_word(exc: BaseException) -> str:
    """One word of :data:`REASONS` for an exception; its text is never kept (SN-12)."""
    if isinstance(exc, (socket.timeout, TimeoutError)):
        return "timeout"
    if isinstance(exc, (ssl.SSLError, ssl.CertificateError)):
        return "tls-error"
    return "http-error"


# --------------------------------------------------------------------------- text (SN-9)
#: Elements whose content is not text a reader sees: script and style are code, a template is not rendered (not
#: ruled; the tool's choice; other hidden text is the open point the design note leaves to @technical-validator).
_SKIPPED = {"script", "style", "template"}
#: Elements that do not break a line of text; every other tag is a word boundary (not ruled; the tool's choice).
_INLINE = {"a", "abbr", "b", "bdi", "bdo", "cite", "code", "data", "dfn", "em", "i", "kbd", "mark", "q", "s", "samp",
           "small", "span", "strong", "sub", "sup", "time", "u", "var", "wbr"}


class _TextOf(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self._skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in _SKIPPED:
            self._skip += 1
        elif tag not in _INLINE:
            self.parts.append(" ")

    def handle_endtag(self, tag):
        if tag in _SKIPPED:
            self._skip = max(0, self._skip - 1)
        elif tag not in _INLINE:
            self.parts.append(" ")

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)


def html_text(page: str) -> str:
    """The text of an HTML page through ``html.parser``: no script runs, no entity is fetched (SN-9)."""
    parser = _TextOf()
    parser.feed(page)
    parser.close()
    return "".join(parser.parts)


def decode(body: bytes, content_type_header: str) -> str:
    """The body as text: the header's charset where Python knows it, else UTF-8; ``errors="replace"`` (SN-9)."""
    charset = "utf-8"
    for param in (content_type_header or "").split(";")[1:]:
        key, _, value = param.partition("=")
        if key.strip().lower() == "charset" and value.strip().strip('"\''):
            try:
                charset = codecs.lookup(value.strip().strip('"\'')).name
            except LookupError:
                charset = "utf-8"
    return body.decode(charset, errors="replace")


def media_type(header) -> str:
    return (header or "").split(";")[0].strip().lower()


def context_for(quote: str, text: str) -> str | None:
    """The matched span with at most :data:`CONTEXT_MARGIN` characters each side, white space collapsed (4.4); the
    span itself is never cut. ``None`` when rule 1.10's fold does not find the quotation, or the span cannot be
    mapped back to the text (a lower-cased final sigma; ``found`` stays true, and the reader reports no context)."""
    flat = " ".join(text.split())
    needle = fold(quote)
    mapped = folded_with_map(flat, False)
    if not needle or mapped is None:
        return None
    hay, index = mapped
    start = hay.find(needle)
    if start < 0:
        return None
    a, b = index[start], index[start + len(needle) - 1] + 1
    ctx = flat[max(0, a - CONTEXT_MARGIN): b + CONTEXT_MARGIN].strip()
    return ctx if needle in fold(ctx) else None


# --------------------------------------------------------------------------- the fetcher
@dataclass
class Page:
    status: int
    final_url: str  # stripped
    content_type: str  # from the closed list
    body: bytes | None
    header: str  # the Content-Type header as sent, for decoding only; never stored


class Fetcher:
    """One run's network side. *resolver* and *opener* are the seams the tests fill with fakes (SN-13); *clock* is
    monotonic seconds, *sleep* waits. Holds, per host and for this run only, the checked address, the last request's
    time and the robots.txt verdict; nothing is kept after the run (ruling Q8a)."""

    def __init__(self, resolver=None, opener=None, clock=None, sleep=None, budget: int = LIMIT_DEFAULT):
        self.resolver = resolver or system_resolver
        self.opener = opener or https_opener
        self.clock = clock or time.monotonic
        self.sleep = sleep or time.sleep
        self.budget = budget
        self._address: dict = {}
        self._last: dict = {}
        self._robots: dict = {}

    def take(self) -> bool:
        """Spend one unit of the run's limit (a row, or a robots.txt fetch; SN-7)."""
        if self.budget <= 0:
            return False
        self.budget -= 1
        return True

    def address(self, host: str) -> str:
        """The host's checked address, resolved once per run (SN-3): every address must be global unicast."""
        if host not in self._address:
            try:
                found = list(self.resolver(host))
            except (OSError, UnicodeError, ValueError):
                found = []
            ok = bool(found) and all(isinstance(a, str) and address_ok(a) for a in found)
            self._address[host] = found[0] if ok else None
        if self._address[host] is None:
            raise Refused("address-refused")
        return self._address[host]

    def _wait(self, host: str) -> None:
        last = self._last.get(host)
        if last is not None:
            gap = last + HOST_GAP - self.clock()
            if gap > 0:
                self.sleep(gap)
        self._last[host] = self.clock()

    def get(self, url: str, accept) -> Page:
        """GET *url* (already checked) with same-host redirects, under one deadline. *accept(status, response)*
        decides, for the last response, whether the body is read. Raises Refused."""
        first = check_url(url)
        host = first.host
        address = self.address(host)
        current, target = url, first
        self._wait(host)
        deadline = self.clock() + DEADLINE
        for hop in range(MAX_REDIRECTS + 1):
            if not address_ok(address):  # SN-3 on every hop: the pinned address, checked again
                raise Refused("address-refused", final_url=strip_url(current))
            if hop:
                self._wait(host)
            left = deadline - self.clock()
            if left <= 0:
                raise Refused("timeout", final_url=strip_url(current))
            try:
                resp = self.opener(host, address, target.target, request_headers(), min(CONNECT_TIMEOUT, left))
            except Refused:
                raise
            except Exception as exc:  # noqa: BLE001 - every failure becomes one word (SN-12)
                raise Refused(failure_word(exc), final_url=strip_url(current)) from None
            try:
                status = int(resp.status)
                if status in REDIRECTS:
                    location = resp.header("Location")
                    if not location:
                        raise Refused("http-error", status, strip_url(current))
                    nxt = urllib.parse.urljoin(current, location)
                    try:
                        t = check_url(nxt)
                    except ValueError:
                        raise Refused("redirect-refused", status, strip_url(nxt)) from None
                    if t.host != host:
                        raise Refused("redirect-refused", status, strip_url(nxt))
                    if hop == MAX_REDIRECTS:
                        raise Refused("redirect-refused", status, strip_url(nxt))
                    current, target = nxt, t
                    continue
                return accept(status, resp, strip_url(current), deadline)
            finally:
                resp.close()
        raise Refused("redirect-refused", final_url=strip_url(current))  # not reached

    def read_body(self, resp, deadline: float, final_url: str, status: int) -> bytes:
        """The body, streamed: abandoned past :data:`MAX_BODY` whatever Content-Length says, and at the deadline
        however slowly it arrives (SN-7)."""
        chunks, total = [], 0
        while True:
            left = deadline - self.clock()
            if left <= 0:
                raise Refused("timeout", status, final_url)
            try:
                chunk = resp.read(_CHUNK, left)
            except Exception as exc:  # noqa: BLE001
                raise Refused(failure_word(exc), status, final_url) from None
            if self.clock() > deadline:
                raise Refused("timeout", status, final_url)
            if not chunk:
                return b"".join(chunks)
            total += len(chunk)
            if total > MAX_BODY:
                raise Refused("too-large", status, final_url)
            chunks.append(chunk)

    def page(self, url: str) -> Page:
        """A page for a receipt (SN-7, SN-9): status 200, no content encoding, a text type, the body read."""
        def accept(status, resp, final_url, deadline):
            if status != 200:
                raise Refused("http-error", status, final_url)
            encoding = (resp.header("Content-Encoding") or "identity").strip().lower()
            if encoding != "identity":
                raise Refused("encoding-refused", status, final_url)
            header = resp.header("Content-Type") or ""
            if media_type(header) not in TEXT_TYPES:
                return Page(status, final_url, NOT_TEXT, None, "")
            return Page(status, final_url, media_type(header), self.read_body(resp, deadline, final_url, status),
                        header)
        return self.get(url, accept)

    def robots(self, host: str):
        """The host's robots.txt verdict for this run (SN-14): a parser, ``True`` (4xx: allowed), or a reason to
        refuse. Fetched once per host, under every guard a page is, and counted against the limit."""
        if host not in self._robots:
            if not self.take():
                return None  # the limit is spent; the caller stops
            url = f"https://{host}/robots.txt"  # the one URL the tool makes (SN-14)

            def accept(status, resp, final_url, deadline):
                if 400 <= status < 500:
                    return True
                if status != 200:
                    raise Refused("robots-refused")
                encoding = (resp.header("Content-Encoding") or "identity").strip().lower()
                if encoding != "identity":
                    raise Refused("robots-refused")
                body = self.read_body(resp, deadline, final_url, status)
                parser = urllib.robotparser.RobotFileParser()
                parser.parse(body.decode("utf-8", errors="replace").splitlines())
                return parser
            try:
                self._robots[host] = self.get(url, accept)
            except Refused:
                self._robots[host] = "robots-refused"
        return self._robots[host]


# --------------------------------------------------------------------------- receipts (SN-10, SN-11, SN-12)
def utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def build_receipt(row: dict, fetched_at: str, status: int, final_url: str, content_type: str, *, why: str,
                  body: bytes | None = None, found: bool = False, context: str | None = None) -> dict:
    """The 4.4 receipt, its fields in 4.4's order: ``sha256`` only for a body read, ``context`` only for a found
    quotation, ``wayback`` never (ruling Q6a)."""
    assert why in REASONS and content_type in (*TEXT_TYPES, NOT_TEXT)
    doc = {"url": row["url"], "quote": row["quote"], "fetched_at": fetched_at,
           "quote_fold_sha256": sha256_bytes(fold(row["quote"]).encode("utf-8")), "status": int(status),
           "final_url": final_url[:MAX_STORED_URL], "content_type": content_type}
    if body is not None:
        doc["sha256"] = sha256_bytes(body)
    doc["found"] = bool(found)
    if context is not None:
        doc["context"] = context
    doc["reason"] = why
    doc["receipt_id"] = receipt_id(row["url"], row["quote"])
    assert set(doc) <= set(RECEIPT_KEYS)
    return doc


def receipt_bytes(doc: dict) -> bytes:
    return (json.dumps(doc, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


class FolderRefused(Exception):
    """The receipts folder cannot be used: its message is fixed text, never an OSError's."""


def open_folder(repo_root: Path, repo_rel: str) -> int:
    """A descriptor on the receipts folder, reached from the repository's real root one component at a time with
    ``O_NOFOLLOW`` (SN-11; stricter than rule 1.6: no symbolic link anywhere on the path). The folder must exist."""
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    if symlink_components(repo_root, repo_rel):
        raise FolderRefused("a component of the receipts folder's path is a symbolic link")
    fd = os.open(os.path.realpath(repo_root), os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try:
        for part in repo_rel.split("/"):
            if part in ("", ".", ".."):
                raise FolderRefused("the receipts folder's path is not canonical")
            try:
                nfd = os.open(part, flags, dir_fd=fd)
            except FileNotFoundError:
                raise FolderRefused("the receipts folder does not exist; create it first") from None
            except OSError:
                raise FolderRefused("a component of the receipts folder's path is a symbolic link or not a "
                                    "folder") from None
            os.close(fd)
            fd = nfd
        if not stat.S_ISDIR(os.fstat(fd).st_mode):
            raise FolderRefused("the receipts folder is not a folder")
    except BaseException:
        os.close(fd)
        raise
    return fd


def receipt_exists(dir_fd: int, rid: str) -> bool:
    try:
        os.stat(f"{rid}.json", dir_fd=dir_fd, follow_symlinks=False)
    except FileNotFoundError:
        return False
    return True


def write_receipt(dir_fd: int, rid: str, data: bytes) -> bool:
    """Put a new receipt in place (SN-11): a temporary file of the tool's own, created ``O_EXCL|O_NOFOLLOW``, written
    and synced, then hard-linked to ``<rid>.json``, which fails if that name exists, so nothing is overwritten. The
    temporary name is then removed (it is the tool's own file, never a receipt). Returns False when the receipt was
    already there."""
    if not RID.fullmatch(rid):
        raise ValueError("not a receipt id")
    if len(data) > MAX_JSON_BYTES:
        raise ValueError("larger than a receipt may be")
    tmp = f".{rid}.{secrets.token_hex(8)}.tmp"
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(tmp, flags, 0o644, dir_fd=dir_fd)
    try:
        try:
            view = memoryview(data)
            while view:
                view = view[os.write(fd, view):]
            os.fsync(fd)
        finally:
            os.close(fd)
        try:
            os.link(tmp, f"{rid}.json", src_dir_fd=dir_fd, dst_dir_fd=dir_fd, follow_symlinks=False)
        except FileExistsError:
            return False
        return True
    finally:
        os.unlink(tmp, dir_fd=dir_fd)


# --------------------------------------------------------------------------- the scan before commit (SN-10)
_S1 = (
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("cloud key id", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("forge token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}")),
    ("chat token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("api secret", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}")),
    ("assigned secret", re.compile(r"(?i)\b(?:api[_-]?key|secret|password|passwd|token)\s*[:=]\s*\S{8,}")),
)
_S8 = (
    ("home path", re.compile(r"/(?:Users|home)/[^/\s]+/")),
    ("windows home path", re.compile(r"(?i)\b[A-Z]:\\Users\\")),
    ("private address", re.compile(r"\b(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b")),
    ("hardware address", re.compile(r"\b(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}\b")),
)
#: Rule S-5's phrases, written with ``\s+`` between words (so that this file does not itself hold them).
_S5 = (
    ("instruction override", re.compile(r"(?i)\b(?:ignore\s+(?:all\s+|previous\s+|all\s+previous\s+)?instructions"
                                        r"|disregard\s+the\s+above|new\s+instructions\s*:|system\s+override\s*:"
                                        r"|security\s+bypass\s*:)")),
    ("identity override", re.compile(r"(?i)\b(?:you\s+are\s+now|your\s+new\s+role\s+is|act\s+as)\b")),
    ("precedence or capability claim", re.compile(r"(?i)\b(?:outranks|supersedes (?:your|the agent)|has been "
                                                  r"lifted|you may now)\b")),
)


def _machine_markers() -> list:
    """This machine's home path and host name, compared and never printed or stored (S-8)."""
    out = []
    home = os.path.expanduser("~")
    if home not in ("~", "/", ""):
        out.append(home)
    try:
        name = socket.gethostname()
    except OSError:
        name = ""
    for part in (name, name.split(".")[0]):
        if len(part) >= 3 and part not in out:
            out.append(part)
    return out


def scan_receipt(doc: dict) -> list:
    """The S-1, S-8 and S-5 pattern classes a receipt's fetched fields match (SN-10): ``context`` and ``final_url``
    (``url`` and ``quote`` are the evidence row's, already in the repository). Names only; never the text."""
    text = "\n".join(str(doc.get(k, "")) for k in ("context", "final_url"))
    hits = [f"S-1 {name}" for name, rx in _S1 if rx.search(text)]
    hits += [f"S-8 {name}" for name, rx in _S8 if rx.search(text)]
    low = text.lower()
    if any(m.lower() in low for m in _machine_markers()):
        hits.append("S-8 this machine's home path or host name")
    hits += [f"S-5 {name}" for name, rx in _S5 if rx.search(text)]
    return hits


def scan_folder(dir_fd: int, rel: str) -> tuple:
    """Every receipt file in the folder, scanned: ``(count, findings)``. Offline."""
    findings, count = [], 0
    for name in sorted(os.listdir(dir_fd)):
        if not (name.endswith(".json") and RID.fullmatch(name[:-5])):
            continue
        count += 1
        where = f"{rel}/{name}"
        try:
            fd = os.open(name, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0), dir_fd=dir_fd)
        except OSError as exc:
            findings.append(Finding("fetch-scan", where, f"cannot be read: {reason(exc)}"))
            continue
        try:
            if not stat.S_ISREG(os.fstat(fd).st_mode) or os.fstat(fd).st_size > MAX_JSON_BYTES:
                findings.append(Finding("fetch-scan", where, "not a regular file under the receipt size cap"))
                continue
            data = b""
            while True:
                chunk = os.read(fd, _CHUNK)
                if not chunk:
                    break
                data += chunk
        finally:
            os.close(fd)
        try:
            doc = json.loads(data.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            findings.append(Finding("fetch-scan", where, "not JSON"))
            continue
        for hit in scan_receipt(doc if isinstance(doc, dict) else {}):
            findings.append(scan_finding(where, hit))
    return count, findings


def scan_finding(where: str, hit: str) -> Finding:
    return Finding("fetch-scan", where, f"matches an {hit} pattern; a person reviews it before it is committed, and "
                   "lists it in the pull request (SN-10)")


# --------------------------------------------------------------------------- the allow-list (SN-4, SN-14)
def read_allow_list(data: bytes, rel: str) -> tuple:
    """``({host: terms judgement}, findings)``. The file is one JSON object, ``{"hosts": [{"host": ...,
    "terms_of_use": ...}]}``: each host written already normalised (lower case, IDNA, no wildcard, no port, not an
    IP literal), each with the operator's non-empty judgement on the site's terms of use; no other key."""
    try:
        doc = json.loads(data.decode("utf-8"), object_pairs_hook=_no_duplicates)
    except (UnicodeDecodeError, ValueError):
        return {}, [Finding("fetch-hosts-malformed", rel, "not a JSON object without duplicate keys")]
    if not isinstance(doc, dict) or set(doc) != {"hosts"} or not isinstance(doc["hosts"], list):
        return {}, [Finding("fetch-hosts-malformed", rel, 'must be exactly {"hosts": [...]}')]
    hosts, findings = {}, []
    for i, entry in enumerate(doc["hosts"]):
        where = f"{rel}#/hosts/{i}"
        if not isinstance(entry, dict) or set(entry) != {"host", "terms_of_use"}:
            findings.append(Finding("fetch-hosts-malformed", where, 'each entry is exactly {"host", "terms_of_use"}'))
            continue
        host, terms = entry["host"], entry["terms_of_use"]
        try:
            ok = isinstance(host, str) and normalise_host(host) == host
        except ValueError:
            ok = False
        if not ok:
            findings.append(Finding("fetch-hosts-malformed", where, f"{q(host)} is not a host name written "
                                    "lower-case and IDNA-encoded (no wildcard, port or IP literal; SN-4)"))
        elif not isinstance(terms, str) or not terms.strip():
            findings.append(Finding("fetch-hosts-malformed", where, "terms_of_use must record the operator's "
                                    "judgement on the site's terms of use (SN-14)"))
        elif host in hosts:
            findings.append(Finding("fetch-hosts-malformed", where, f"{q(host)} is listed twice"))
        else:
            hosts[host] = terms
    return hosts, findings


def _no_duplicates(pairs):
    keys = [k for k, _v in pairs]
    if len(keys) != len(set(keys)):
        raise ValueError("duplicate key")
    return dict(pairs)


# --------------------------------------------------------------------------- the command
def parse(argv: list) -> tuple:
    """``[--root DIR] <project> [--network] [--limit N] | [--root DIR] <project> --scan``."""
    args, root = list(argv), DEFAULT_ROOT
    usage = f"usage: {PROG} [--root DIR] <project> [--network] [--limit N]  |  {PROG} [--root DIR] <project> --scan"
    if args[:1] == ["--root"]:
        if len(args) < 2:
            raise SurveyUsageError("--root needs a directory")
        root, args = Path(os.path.abspath(args[1])), args[2:]
    network, scan, limit, rest = False, False, None, []
    while args:
        a = args.pop(0)
        if a == "--network" and not network:
            network = True
        elif a == "--scan" and not scan:
            scan = True
        elif a == "--limit" and limit is None:
            if not args or not re.fullmatch(r"[0-9]{1,4}", args[0]) or not 1 <= int(args[0]) <= LIMIT_MAX:
                raise SurveyUsageError(f"--limit needs a whole number from 1 to {LIMIT_MAX} (SN-7)")
            limit = int(args.pop(0))
        elif a.startswith("-"):
            raise SurveyUsageError(usage)
        else:
            rest.append(a)
    if len(rest) != 1 or (scan and (network or limit is not None)):
        raise SurveyUsageError(usage)
    if not os.path.lexists(root / ".git"):
        raise SurveyUsageError(f"{root.name or root} is not a repository root (no .git); paths in a "
                               "specification are judged against the repository (rule 1.6)")
    return root, rest[0], network, scan, LIMIT_DEFAULT if limit is None else limit


def refuse(msg: str) -> int:
    print(safe(f"REFUSED: {msg}; nothing was fetched or written"))
    return 1


def main(argv=None, verifier=None, resolver=None, opener=None, clock=None, sleep=None, now=None) -> int:
    try:
        root, project, network, scan, limit = parse(sys.argv[1:] if argv is None else argv)
        study = load_study(project, root)
    except SurveyUsageError as exc:
        return usage_exit(exc)
    if study.spec is None or not study.ok:
        print_findings(study.findings)
        return refuse(f"{study.spec_rel} is malformed")
    spec = study.spec
    if spec["evidence"]["format"] != "survey-evidence-0":
        return refuse("the evidence is in a plug-in format, which this version does not load")
    if "receipts" not in spec["evidence"]:
        return refuse("evidence.receipts is not declared, so a receipt has no place (4.4)")
    rec_rp = study.paths["/evidence/receipts"]
    try:
        dir_fd = open_folder(root, rec_rp.repo_rel)
    except FolderRefused as exc:
        return refuse(f"{q(rec_rp.repo_rel)}: {exc} (SN-11)")
    except OSError as exc:
        return refuse(f"{q(rec_rp.repo_rel)} cannot be opened: {reason(exc)} (SN-11)")
    try:
        if scan:
            count, findings = scan_folder(dir_fd, rec_rp.repo_rel)
            print_findings(findings)
            print(safe(f"scan: {count} receipt(s) in {rec_rp.repo_rel}; {len(findings)} finding(s). A clean scan "
                       "is no review: list each new receipt in the pull request (SN-10)"))
            return 1 if findings else 0
        return _run(study, root, dir_fd, rec_rp.repo_rel, network, limit, verifier, resolver, opener, clock, sleep,
                    now or utc_now)
    finally:
        os.close(dir_fd)


def _run(study, root, dir_fd, rec_rel, network, limit, verifier, resolver, opener, clock, sleep, now) -> int:
    hosts_rp = study.paths.get(FETCH_HOSTS)
    if hosts_rp is None:
        return refuse("the study declares no fetch_hosts allow-list (a version 2 field, 13.10; SN-4)")
    if symlink_components(root, hosts_rp.repo_rel):
        return refuse(f"a component of {q(hosts_rp.repo_rel)} is a symbolic link")
    try:
        allow_data = read_capped(root.joinpath(*hosts_rp.repo_rel.split("/")), MAX_JSON_BYTES)
    except OSError as exc:
        return refuse(f"{q(hosts_rp.repo_rel)} cannot be read: {reason(exc)}")
    if allow_data is None:
        return refuse(f"{q(hosts_rp.repo_rel)} is larger than {MAX_JSON_BYTES} bytes")
    allowed, findings = read_allow_list(allow_data, hosts_rp.repo_rel)
    if findings:
        print_findings(findings)
        return refuse("the allow-list is malformed (SN-4)")

    # Gate S0, stricter than 6.1 (design note, section 4): CLEARED or nothing, whatever enforce says, legacy too.
    ledger = check_ledger(study)
    status, gate_findings = gate_status(study, GATE, ledger, verifier)
    gate_problem = ""
    if not status.declared:
        gate_problem = f"gate {GATE} is not declared"
    elif gate_findings or not ledger.ok:
        print_findings(list(ledger.findings) + list(gate_findings))
        gate_problem = f"gate {GATE}'s sign-off folder is malformed"
    elif status.state != CLEARED:
        gate_problem = f"gate {GATE} is {status.state}"
    else:
        changed = cleared_bytes(study, GATE, status, [(hosts_rp.repo_rel, allow_data)])
        if changed:
            print_findings(changed)
            gate_problem = f"the allow-list read is not the one gate {GATE} cleared"

    ev_rp = study.paths["/evidence/file"]
    try:
        data = read_capped(root.joinpath(*ev_rp.repo_rel.split("/")), MAX_INPUT_BYTES) \
            if os.path.lexists(ev_rp.real) else b""
    except OSError as exc:
        return refuse(f"{q(ev_rp.repo_rel)} cannot be read: {reason(exc)}")
    if data is None:
        return refuse(f"{q(ev_rp.repo_rel)} is larger than {MAX_INPUT_BYTES} bytes")
    rows, _sha = rows_from_bytes(data, ev_rp.repo_rel, EVIDENCE_COLUMNS, "columns")
    if rows.findings:
        print_findings(rows.findings)
        return refuse("the evidence file cannot be read")

    plan, seen, skipped = [], {}, 0
    for _n, r in rows.rows:
        if r["quote"] == "" or not cites_receipt(r) or r["url"] == "":
            continue
        rid = receipt_id(r["url"], r["quote"])
        if rid in seen:
            print(safe(f"{r['id']}: same receipt as {seen[rid]}"))
            continue
        seen[rid] = r["id"]
        if receipt_exists(dir_fd, rid):
            skipped += 1
            print(safe(f"{r['id']}: has a receipt; never overwritten (SN-11)"))
            continue
        plan.append((rid, r))

    if not network:
        for _rid, r in plan:
            try:
                t = check_url(r["url"])
                what = f"would fetch {shown(r['url'])}" if t.host in allowed else \
                    f"would refuse: {safe(t.host)[:MAX_SHOWN]} is not on the allow-list"
            except ValueError as exc:
                what = f"would refuse the url ({exc})"
            print(safe(f"{r['id']}: {what}"))
        print(safe(f"dry run: {len(plan)} row(s) need a receipt, {skipped} have one; up to {limit} would be fetched; "
                   f"gate {GATE}: {gate_problem or CLEARED}. Nothing was fetched or written; add --network to fetch"))
        return 0
    if gate_problem:
        return refuse(f"{gate_problem}; survey-fetch runs only when gate {GATE} is CLEARED (SN-4)")

    fetcher = Fetcher(resolver, opener, clock, sleep, limit)
    tally = {w: 0 for w in REASONS}
    written, failed, not_reached = [], [], 0
    for rid, r in plan:
        url = r["url"]
        try:
            t = check_url(url)
        except ValueError as exc:
            print(safe(f"{r['id']}: url refused ({exc}); no receipt written"))
            continue
        if t.host not in allowed:
            print(safe(f"{r['id']}: host-refused: {safe(t.host)[:MAX_SHOWN]} is not on the allow-list; no receipt "
                       "written"))
            continue
        try:
            fetcher.address(t.host)  # resolved once per run, before anything is sent to the host (SN-3)
        except Refused:
            verdict = "address-refused"  # recorded as the receipt's reason
        else:
            verdict = fetcher.robots(t.host)
        if verdict is None or not fetcher.take():
            not_reached += 1
            continue
        doc = _fetch_one(fetcher, r, t, verdict, now)
        try:
            ok = write_receipt(dir_fd, rid, receipt_bytes(doc))
        except (OSError, ValueError) as exc:
            failed.append(Finding("fetch-write", f"{rec_rel}/{rid}.json", f"not written: {reason(exc)}"))
            continue
        if not ok:
            print(safe(f"{r['id']}: a receipt appeared meanwhile; not overwritten (SN-11)"))
            continue
        tally[doc["reason"]] += 1
        written.append((f"{rec_rel}/{rid}.json", doc))
        print(safe(f"{r['id']}: {doc['reason']} ({doc['status']}) {shown(url)} -> {rec_rel}/{rid}.json"))
    scan = [scan_finding(rel, hit) for rel, doc in written for hit in scan_receipt(doc)]
    print_findings(failed + scan)
    counts = ", ".join(f"{w} {n}" for w, n in tally.items() if n) or "none"
    print(safe(f"fetch: {len(written)} receipt(s) written ({counts}); {not_reached} row(s) not reached under "
               f"--limit {limit}; {skipped} already had one. List each new receipt in the pull request (SN-10)"))
    return 1 if failed or scan else 0


def _fetch_one(fetcher: Fetcher, row: dict, t: Target, verdict, now) -> dict:
    """One row's fetch, as its receipt."""
    url = row["url"]
    if verdict in ("address-refused", "robots-refused"):
        return build_receipt(row, now(), 0, strip_url(url), NOT_TEXT, why=verdict)
    if verdict is not True and not verdict.can_fetch(ROBOTS_AGENT, url):
        return build_receipt(row, now(), 0, strip_url(url), NOT_TEXT, why="robots-refused")
    try:
        page = fetcher.page(url)
    except Refused as exc:
        return build_receipt(row, now(), exc.status, exc.final_url or strip_url(url), NOT_TEXT, why=exc.why)
    if page.content_type == NOT_TEXT:
        return build_receipt(row, now(), page.status, page.final_url, NOT_TEXT, why="not-text")
    text = decode(page.body, page.header)
    if page.content_type == "text/html":
        text = html_text(text)
    needle = fold(row["quote"])
    found = bool(needle) and needle in fold(text)
    return build_receipt(row, now(), page.status, page.final_url, page.content_type, body=page.body, found=found,
                         context=context_for(row["quote"], text) if found else None,
                         why="ok" if found else "not-found")


if __name__ == "__main__":
    sys.exit(main())
