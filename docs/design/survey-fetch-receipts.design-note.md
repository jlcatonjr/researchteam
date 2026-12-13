# Design note: fetch receipts for the survey toolkit

**Status:** draft for the operator's rulings (row S2f of `plans/2026-W50/orthodoxllm-survey-toolkit-completion.steps.csv`;
plan `orthodoxllm-survey-toolkit-completion.plan.md`). Written as a draft that decided nothing; **ruled on 2026-12-12, see "Rulings"**. Where the text of a
choice and that section differ, the section holds. @security reviewed commit 05bb875 on 2026-12-12: CONDITIONAL PASS, the note may go to
the operator; no network code yet. Its conditions are section 9. No network code exists in the toolkit, and none is
written until this note is ruled.

## Rulings (operator, 2026-12-12, in the session's picker)

| Q | Ruling |
|---|---|
| 1 | (a) Locators first: the requester writes a locator for each counted row, then fetching supplies receipts; the plan's expectation is corrected. |
| 2 | (a) Hosts from an allow-list file covered by gate S0; `survey-fetch` needs S0 cleared. |
| 3 | (a) A cross-host redirect is not followed; recorded `redirect-refused` with the stripped target. |
| 4 | (a) A receipt is never overwritten. |
| 5 | (a) No gate covers receipts; the validator warns if a gate's `covers` lists the receipts folder. |
| 6 | (a) No archive copies in version 1. |
| 7 | (a) SN-1 to SN-14 (section 9) are committed and binding on the code. |
| 8 | (a) No persistent cache; the receipt's `sha256` is the record. |
| Wider fold | 5.4 is amended for the query-plan runner only. A receipt's `found` stays on rule 1.10's standard fold; the fetch tool does not use the wider fold. |
| Clock | Separate modules are named as exemptions in the `CLOCK_MODULES` test. For fetch, the network module that needs timestamps and deadlines is the named exemption; other step modules stay clock-free. Rule 1.5's text changes only by naming the exemption, in the implementation PR. |
| Hidden HTML text | (operator, 2026-12-12) Drop script, style, template and noscript, and elements with the `hidden` attribute, `aria-hidden="true"`, or an inline `display:none` / `visibility:hidden` style; no CSS files are read; text hidden by CSS classes, off-screen positioning, clipping, zero size or colour still counts. |

Sources: `docs/survey-toolkit.md` (rules 1.2-1.10; 4.1; 4.4 "Fetch receipt"; 5.4; 6.1; 7; 13.8; 13.9),
`scripts/survey/survey_evidence.py` (`receipt_id`, `cites_receipt`, `refind_quotation`, `receipt_problem`,
`_check_citation`), `scripts/survey/survey_quotecheck.py`, `scripts/survey/survey_gates.py`,
`scripts/survey/survey_core.py`, plan rows S2, S2a, S2f, S2m and the plan's entry "Progress, 2026-12-12".

## 1. The problem, and what fetching adds

| Item | Today | Source |
|---|---|---|
| Receipt shape | Defined: one JSON file per receipt, `<evidence.receipts>/<receipt id>.json`, thirteen fields. | 4.4 |
| Receipt reader | Written. `survey-quotecheck` re-finds a quotation in a receipt only when `found` is `true` and the quotation occurs in its `context`. The cached page is not read. | 13.9; `survey_quotecheck.py` |
| Receipt writer | Not written. A row with no receipt is reported "needs a receipt; nothing was fetched" and, in a counted tier of a `draft` or `active` study, fails the run (`quote-not-found`). | 13.9 |
| `refind_quotation` | A stub that returns `None` ("not checked"); `survey-validate` and `survey-rows` do not call the re-finder. | `survey_evidence.py`; plan row S2 |

Fetching adds one thing: a writer that, for a row whose `locator` is not a text-store locus, fetches the row's
`url`, looks for the quotation, and writes the receipt that the reader already checks.

**What fetching does not add: a locator.** `locator-missing` is raised by `_check_citation` for a *counted row
whose `locator` is empty*. Such a row cites nothing: `cites_receipt` is true only for a non-empty locator that is
not `<work slug>#p<N>`. A receipt is found by `url` and quote, but the check that raises `locator-missing` stops
before it looks for one. By this note's reading of rule 1.3 (nothing is inferred; it names "a link, a basis and a
code"), a tool does not write the locator either. So:

- the 191 `locator-missing` errors in OrthodoxLLM's study are **not cleared by fetching alone**. Each row also needs
  a locator written by a named agent or person (a page, section or anchor of the cited source);
- once it has one, the row cites a receipt, and fetching can then supply that receipt;
- the plan's statement that the errors "resolve once step G merges" was already marked untested (plan,
  "Two statements above are expectations, not findings"). This note finds a reason it would not hold as stated.

See Question 1.

## 2. What a receipt records

The fields are fixed by 4.4. This note adds no field; it states how the writer fills each.

| Field | Filled with | Note |
|---|---|---|
| `url` | the row's `url`, byte for byte | the receipt id is computed from it |
| `quote` | the row's `quote`, byte for byte | |
| `fetched_at` | UTC time of the response, `YYYY-MM-DDTHH:MM:SSZ` | rule 1.5's named exception |
| `quote_fold_sha256` | SHA-256 of the quote folded (rule 1.10) | rule 1.10 unchanged |
| `status` | HTTP status, integer | a transport failure is `0` with `reason` (proposed) |
| `final_url` | the URL after same-host redirects, stripped of userinfo, query and fragment, length-capped | SN-5, SN-12 |
| `content_type` | always written, from a closed list: `text/html`, `text/plain`, or `not-text` for any other type; never the header as sent | SN-9; main's reader requires the field (`survey_evidence.py`; 4.4 lets only `sha256`, `context`, `wayback` be absent). On a transport failure with no response, `not-text` too (proposed) |
| `sha256` | SHA-256 of the body bytes as received with `Accept-Encoding: identity` (no content decoding is done, since any other `Content-Encoding` is refused) | absent on failure; SN-7 |
| `found` | whether the quotation occurs in the decoded text under rule 1.10's fold | the reader re-checks; `found` alone never re-finds. The wider fold is not used here (ruled, below) |
| `context` | the whole matched span with at most about 100 characters each side, whitespace collapsed | absent on failure or non-text; scanned before commit (below) |
| `reason` | a closed list: `ok`, `not-found`, `http-error`, `too-large`, `not-text`, `encoding-refused`, `host-refused`, `address-refused`, `redirect-refused`, `timeout`, `tls-error`, `robots-refused` (proposed) | never exception text (SN-12) |
| `wayback` | absent in version 1 | Question 6 |
| `receipt_id` | first 24 hex of SHA-256(URL + LF + quote folded without spaces) | as `receipt_id()` computes it now |

A refused redirect's target, wherever it is recorded or printed, is stripped of userinfo, query and fragment and
length-capped, as `final_url` is (SN-12).

**A limit of the shape.** The reader re-finds the quotation inside `context`, so `context` must hold the whole
quotation plus its margins. The writer never truncates the matched span (proposed reading of "at most about 100
characters each side of the quote").

**Closed (operator, 2026-12-12): the wider fold in `found`.** 5.4 is amended for the query-plan runner only. A
receipt's `found` uses rule 1.10's standard fold; a fetched page set with a long s or ligatures may therefore be
`found: false`.

**`context` is fetched text, and it is committed.** It is the only fetched text that persists (SN-10). Before a
commit, new receipts are scanned for the S-1, S-8 and S-5 patterns, and each new receipt is listed in the pull
request for a person to review. `context` is never shown to an agent as instructions.

**Closed (operator, 2026-12-12): hidden HTML text.** Text extracted with `html.parser` can include text a reader
of the page does not see. This was left open for @technical-validator; the operator ruled it (see "Rulings", "Hidden
HTML text"; contract 13.10). Obviously hidden text is dropped; text hidden by CSS classes, off-screen positioning,
clipping, zero size or colour still counts, so a quotation may still be "found" in text no reader sees.

**The cached bytes.** Ruled (Q8a): no persistent cache. The body is held in memory for one fetch and discarded;
the receipt's `sha256` is the record. 4.4 says the page "is cached only in a folder the repository ignores"; under
Q8(a) 4.4 needs a status note saying no cache is kept. SN-11's cache rules apply only if a cache is ever added,
which would need a new ruling.

**Size and run limits:** response body 5 MiB, streamed and abandoned past the cap whatever `Content-Length` says
(`too-large`); receipt file under the existing `MAX_JSON_BYTES` that `receipt_problem` enforces; one fetch per row;
per-run row limit `--limit`, default 50, hard maximum 500 (proposed numbers; SN-7). robots.txt requests count
toward the limits.

## 3. The network boundary

| Point | Proposal |
|---|---|
| Which command | `survey-fetch` only. No other survey module imports `urllib.request`, `http.client` or `socket` (SN-1). |
| Clock | `tests/test_survey_quotecheck.py` bars step G modules from importing `time` and `datetime`. Ruled (operator, 2026-12-12): the network module that needs timestamps and deadlines is named as an exemption in the `CLOCK_MODULES` test; other step modules stay clock-free; rule 1.5's text changes only by naming the exemption, in the implementation PR. |
| Opt-in | Without `--network`, a dry run: it prints what it would fetch and exits 0. |
| What it fetches | Only rows of the evidence file that cite a receipt and have none. Never a URL from the command line or from fetched content, except a same-host `Location` header (SN-8). |
| Writes | Only new receipt files (SN-11). Never edits the evidence file. |
| Paths | `evidence.receipts` (and any future cache root) is canonicalised and must resolve inside the repository (rule 1.6); no symbolic link on the path (this note's rule, stricter than 1.6, which allows a link that resolves inside the repository); the receipt file name must be the validated 24-hex id; files opened `O_EXCL|O_NOFOLLOW` and written atomically (SN-11). |
| Schemes and ports | `https`, port 443 only; a URL with userinfo is refused (SN-2). |
| Hosts | An operator allow-list file, exact match after lower-casing and IDNA normalisation; gate S0 covers it (SN-4). Declaring it is a proposed contract and schema change: the specification has no such field, unknown keys are errors (`survey_spec.py`), and the field must join the files S0 must cover (`MUST_BE_S0`). |
| Addresses | The host is resolved once; every address must be global unicast; IP-literal hosts are refused; the connection goes to the checked address, with the host name kept for SNI and `Host`, and is never resolved again (SN-3). |
| Redirects | Same scheme, host and port only, at most 5, each hop checked under SN-3. A cross-host redirect is not followed; the receipt records `redirect-refused` and the stripped target (SN-5). |
| TLS | `ssl.create_default_context()`, host name checked, TLS 1.2 or later; no option turns it off (SN-2). |
| Time | Connect 10 s; a 30 s wall-clock deadline per URL across all redirects and reads, so a slow drip cannot extend it (SN-7). |
| Encoding | `Accept-Encoding: identity`; any other `Content-Encoding` is refused (`encoding-refused`) (SN-7). |
| Credentials | None: `ProxyHandler({})`, no cookie jar, no `Authorization`, no `.netrc`, no client certificate, no `Referer`; a fixed generic `User-Agent` (SN-6). |
| Rate | One request at a time, at least 1 s apart per host (SN-7). |
| robots.txt | Fetched under the same guards (SN-2 to SN-7: address pinning, redirects, deadline, cap). 4xx means allowed; 5xx or timeout means refused (SN-14). |
| Terms of use | Each allow-list entry records the operator's judgement on the site's terms (SN-14). |
| Content | `text/html` and `text/plain` only; HTML text via stdlib `html.parser`; decoded with `errors="replace"`; no PDF or XML parsing (SN-9). |
| Library | Standard library only (rule 1.7). |

## 4. Receipts and gates

- Gates today (6.1) are S0, S5, S6 and S8. None covers `evidence.receipts`, as none covers the evidence file.
- The allow-list file is declared in the specification (a proposed contract change, section 3) and covered by
  gate S0. `survey-fetch` refuses unless S0 is `CLEARED` (SN-4). This is stricter than 6.1, and `survey-fetch`
  overrides it explicitly in two cases: an S0 with `enforce: build-only` does not let it run uncleared, and a
  `legacy` study with S0 undeclared does not let it run either (6.1; `survey_gates.py`).
- Fetching writes only new receipt files. It changes no covered file, so it **does not un-clear a signed gate**,
  provided no gate's `covers` lists the receipts folder.
- The validator warns when a gate's `covers` lists the receipts folder, since every fetch would then un-clear it
  (proposed).

See Question 5.

## 5. Offline reproducibility

- `survey-quotecheck` needs only the receipt file: it re-finds the quotation in `context`. That stays.
- Without the network, `receipt_problem` on main checks a receipt's id, `url`, folded quote and required and extra
  fields, and the types of `quote` and `context` only. Checking `quote_fold_sha256` against `quote`, and the types
  of the other fields, is proposed.
- `sha256` records which bytes were fetched. Without a kept copy it can be compared only with a later re-fetch.
- A receipt is a record of one fetch. A later re-fetch may give different bytes; that is a new fact, not a failed
  check.

## 6. Privacy (S-8)

- A receipt holds only the thirteen fields. No local path, user name, host name, IP address, proxy or environment
  value enters any field.
- `reason` is one word from a closed list; exception text is never copied anywhere.
- `final_url` and any refused redirect target are always stripped of userinfo, query and fragment, and
  length-capped.
- Logs and standard output show host and path only, never query strings, headers or exception text. No log file
  is committed.
- Tests assert, on every receipt written, that no field contains the test machine's home path or host name.

## 7. What stays refused

- Fetching from any command but `survey-fetch`, or without `--network`.
- Any scheme but `https`, any port but 443, userinfo in a URL, IP-literal hosts, non-global addresses.
- Following a redirect to another host, scheme or port.
- Sending credentials, cookies, a client certificate or a `Referer`; turning off TLS checks.
- Content types outside the list; PDF and XML parsing; compressed encodings.
- Overwriting or deleting a receipt.
- Writing a `locator`, `quote`, `url` or any evidence cell from fetched text (rule 1.3, SN-10).
- Reading any cache in any check (13.9).
- Any write to a third party, such as an archive save request, without its own review (SN-14).
- The query-plan runner (row S2q); this note does not touch it.

## 8. Test strategy without network in CI

- The fetch layer takes an opener and a resolver. Tests pass fakes. `socket.socket` is patched to raise for the
  survey tests, so any real connection fails (SN-13).
- A test asserts no survey module but `survey-fetch`'s imports `urllib.request`, `http.client` or `socket` (SN-1).
- Required by SN-13: DNS rebinding (public, then private); redirect to a private address; gzip bomb; slow drip
  past the deadline; body over the cap with no `Content-Length`; a symlinked receipts or cache path; traversal in
  `evidence.receipts`.
- Also: found; not found; non-text; same-host redirect; cross-host redirect refused and its target stripped;
  userinfo refused; robots.txt disallow, 4xx and 5xx; existing receipt not overwritten; dry run without
  `--network`; row limit default and maximum; receipt id and fold hash match `receipt_id()`; the reader accepts
  what the writer wrote; S-8 field scan.
- An optional live smoke test runs only by hand, behind an environment variable, never in CI.

## 9. @security's conditions

**Offline conditions** (step G design review, as briefed in row S2a; met by PR 325): the re-finding fold is
separate from rule 1.10; a splice is reported and never accepted; packets are blind.

**What the plan records of the step G review.** The plan's entry of 2026-12-12 and row S2a record a CONDITIONAL PASS
with eleven network conditions and three offline ones, and row S2f says this note must restate them. The three
offline briefs are above. For the eleven network conditions the plan records the count only, with no brief of
each, so no one-to-one mapping can be made from the record. Each brief the plan does record maps as follows:

| Recorded brief (row S2a, plan 2026-12-12) | Covered by |
|---|---|
| "eleven conditions for any network code" | SN-1 to SN-14 as a whole (Q7a) |
| "network reads; what is stored" (S2a's scope) | SN-1 to SN-9 (network reads); SN-10 to SN-12 (what is stored) |
| re-finding fold separate from rule 1.10 | offline; PR 325 |
| a splice is reported and never accepted | offline; PR 325 |
| packets blind | offline; PR 325 |

**@security's conditions, 2026-12-12 (design review of commit 05bb875); they replace the unrecorded conditions of
the step G design review.**

- **SN-1** Only `survey-fetch` opens sockets, and only with `--network`; without it, a dry run. A test asserts no
  other survey module imports `urllib.request`, `http.client` or `socket`.
  *(Note, not @security's text: the network module is the named exemption in the `CLOCK_MODULES` test,
  ruled by the operator on 2026-12-12; section 3, "Clock".)*
- **SN-2** https only, port 443 only; refuse URLs with userinfo; `ssl.create_default_context()` with hostname
  checking and TLS 1.2+; no option turns this off.
- **SN-3** Resolve the host once; refuse unless every address is global unicast (deny loopback, RFC 1918,
  100.64/10, 169.254/16 incl. metadata, 0/8, `::`, fc00::/7, fe80::/10, IPv4-mapped/6to4/NAT64 forms); refuse
  IP-literal hosts; connect to the checked address (hostname kept for SNI and Host), never resolve again; repeat
  on every redirect hop and on the robots.txt fetch.
- **SN-4** Hosts from an operator allow-list file: lowercased, IDNA-normalised, exact match (no suffix/wildcard);
  gate S0 covers the file; `survey-fetch` blocks unless S0 is CLEARED.
- **SN-5** Redirects only to the same scheme, host and port, at most 5, each hop checked under SN-3; a cross-host
  redirect is recorded `redirect-refused` and not followed.
- **SN-6** No ambient authority: `ProxyHandler({})`, no cookie jar, no Authorization, no .netrc, no client
  certificate, no Referer; fixed generic User-Agent.
- **SN-7** Limits: connect 10 s; 30 s wall-clock deadline per URL across all redirects; streamed 5 MiB cap
  ignoring Content-Length; `Accept-Encoding: identity` and refuse any other Content-Encoding (or stream-decompress
  under the same cap); per-run row limit with a default and a hard maximum; one request at a time, at least 1 s
  apart per host; robots.txt requests count toward the limits.
- **SN-8** URLs only from evidence rows; never from the command line or fetched content, except a same-host
  Location header; the tool never builds or edits a URL.
- **SN-9** Content types: closed list (`text/html`, `text/plain`); anything else recorded `not-text` and never
  parsed; no PDF or XML parsing in v1; HTML text via stdlib `html.parser`, no script execution, no external
  entities; decode with `errors="replace"`; `content_type` written only as a value from the list; nothing fetched
  reaches eval, exec, a shell or a template.
- **SN-10** Fetched text stays data (C-4): never a locator, quote, URL, evidence cell or command; `context` is the
  only fetched text that persists, bounded, never printed to an agent as instructions; new receipts scanned (S-1,
  S-8, S-5 patterns) before commit and listed in the PR for review.
- **SN-11** Writes create new files only; receipt file name must be the validated 24-hex id; receipts folder and
  cache root canonicalised and must resolve inside the repository; `O_EXCL|O_NOFOLLOW`, atomic; nothing
  overwritten or deleted; the cache never committed and never read by a check.
- **SN-12** Privacy and logging: no machine detail in receipts; `reason` from a closed list; `final_url` and any
  refused redirect target always stripped of userinfo, query and fragment, and length-capped; logs and stdout show
  host and path only, never query strings, headers or exception text; no committed log files.
- **SN-13** CI never touches the network: `socket.socket` patched to raise, fake opener and resolver. Required
  tests: rebinding (public then private), redirect to a private address, gzip bomb, slow drip past the deadline,
  body over the cap with no Content-Length, a symlinked receipts or cache path, traversal in `evidence.receipts`.
- **SN-14** Obey robots.txt fetched under SN-2 to SN-7; 4xx means allowed, 5xx or timeout means refused; each
  allow-list entry records the operator's judgement on the site's terms of use; any write to a third party (e.g.
  an archive save request) needs its own review.

This note takes SN-7's first branch (refuse any other `Content-Encoding`), not stream decompression.

## 10. Questions for the operator

The recommended option is first in each. Every question was ruled (a) on 2026-12-12 (see "Rulings"); the other
options are kept as history.

1. **Ruled: (a).** **The 191 `locator-missing` errors.** Fetching cannot clear them without a locator. (a) The requester writes a
   locator for each counted row, then `survey-fetch` supplies receipts; the plan's expectation is corrected to say
   so. (b) A contract rule that a row with a `url` and no locator cites a receipt (a new contract version; 1.3
   still forbids the tool writing the locator). (c) Leave the errors as they are.
2. **Ruled: (a).** **Hosts.** (a) An allow-list file covered by gate S0; `survey-fetch` needs S0 cleared. (b) Any public host,
   with the address checks only. *@security: requires 2a; rejects 2b.*
3. **Ruled: (a).** **A cross-host redirect.** (a) Not followed; the receipt records `redirect-refused` and the stripped target; a
   person edits the row's `url` if the target is right. (b) Followed when the target host is also on the
   allow-list. *@security: accepts 3a.*
4. **Ruled: (a).** **An existing receipt.** (a) Never overwritten; a re-fetch is refused while the file exists, and a person deletes
   it first (S-4). (b) `--refetch` overwrites, printing the old receipt's hash. *@security: requires 4a; rejects
   4b.*
5. **Ruled: (a).** **Receipts and gates.** (a) No gate covers receipts; the validator warns if a gate's `covers` lists the
   receipts folder. (b) A new gate over receipts (a contract change; every fetch un-clears it). *@security:
   accepts 5a.*
6. **Ruled: (a).** **Archive copies (`wayback`).** (a) Not in version 1; the field stays absent. (b) Ask an archive for a copy on
   request. *@security: requires 6a for version 1.*
7. **Ruled: (a).** **@security's conditions.** (a) SN-1 to SN-14 as recorded in section 9 are binding on the code. (b) Code
   against this note's earlier proposed conditions. *@security: requires 7a with SN-1 to SN-14.*
8. **Ruled: (a).** **The cache.** (a) No persistent cache; the receipt's `sha256` is the record (@security's recommendation).
   (b) A per-run cache deleted at the end of each run, with the operator ruling that this is consistent with PS-1.
   (c) A persistent untracked cache (needs a PS-1 ruling; @security does not recommend).
