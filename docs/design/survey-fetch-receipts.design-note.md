# Design note: fetch receipts for the survey toolkit

**Status:** draft for the operator's rulings (plan `plans/2026-W50/orthodoxllm-survey-toolkit-completion.plan.md`,
row S2f). It decides nothing. No network code exists in the toolkit, and none is written until this note is ruled.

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
before it looks for one. Rule 1.3 (nothing is inferred) forbids a tool writing the locator. So:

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
| `status` | HTTP status, integer; absent field not allowed | a transport failure is `0` with `reason` (proposed) |
| `final_url` | the URL after same-host redirects | see 3 |
| `content_type` | media type from the response header, parameters dropped | |
| `sha256` | SHA-256 of the response body as received (after transfer decoding, before any text decoding) | absent on failure |
| `found` | whether the quotation occurs in the decoded text under rule 1.10's fold or the wider comparison of 5.4 | the reader re-checks; `found` alone never re-finds |
| `context` | at most about 100 characters each side of the match, whitespace collapsed | absent on failure or non-text |
| `reason` | a fixed vocabulary: `ok`, `not-found`, `http-error`, `too-large`, `not-text`, `host-refused`, `redirect-refused`, `timeout`, `tls-error`, `robots-refused` (proposed) | free text never carries a machine detail (section 6) |
| `wayback` | an archive URL, only when asked for | see Question 6 |
| `receipt_id` | first 24 hex of SHA-256(URL + LF + quote folded without spaces) | as `receipt_id()` computes it now |

**A limit of the shape.** `context` holds about 100 characters each side of the match, and the reader re-finds the
quotation inside `context`. The context must therefore contain the whole quotation plus its margins. The writer
writes the whole matched span with up to 100 characters each side, never a truncated span (proposed reading of
"at most about 100 characters each side of the quote").

**The cached bytes.** 4.4 says the page is cached only in an ignored folder and never committed.

| Choice | Where | Note |
|---|---|---|
| A | `tmp/survey-fetch-cache/<sha256>` under the repository root | `tmp/` is already ignored by the managed `.gitignore`; rule 1.6 holds; file name is the body hash, so no URL or machine detail is in the path |
| B | no cache at all | simplest; a receipt can then never be re-derived from bytes, only re-fetched |

Recommendation: **A**, with a size cap. The cache is a convenience and is never read by any check (13.9 keeps
that). PS-1 notes: the cache can be rebuilt from public sources, so it may stay untracked.

**Size caps (proposed):** response body 5 MiB, read in a stream and abandoned past the cap (`too-large`); receipt
file under the existing `MAX_JSON_BYTES` that `receipt_problem` already enforces; at most one fetch per row and a
per-run row limit given on the command line.

## 3. The network boundary

| Point | Proposal |
|---|---|
| Which command | A new bridge command, `survey-fetch`. No other command opens a socket; `survey-quotecheck`, `survey-validate` and `survey-rows` stay offline. |
| Opt-in | `survey-fetch` refuses without `--network`. Without it, it prints what it would fetch and exits 0 (a dry run). |
| What it fetches | Only rows of the evidence file that cite a receipt and have none. Never a URL given on the command line. |
| Writes | Only new receipt files in `evidence.receipts` and the cache. Never overwrites a receipt (Question 4). Never edits the evidence file. |
| Schemes | `https` only. `http`, `file`, `ftp`, `data` and every other scheme refused. |
| Hosts | Either an allow-list file covered by gate S0, or any public host (Question 2). In both cases: a host that resolves to a loopback, private, link-local or multicast address is refused. |
| Redirects | Followed only to the same host and scheme, at most 5. A redirect to another host is not followed: the receipt records `redirect-refused` and the target (Question 3). |
| TLS | Standard library `ssl.create_default_context()`; certificate and host name checked; no option turns that off. |
| Timeouts | Connect 10 s, total read 30 s per URL. |
| Credentials | None. No cookies, no `Authorization`, no proxy credentials, no `.netrc`; environment proxies ignored. A fixed generic `User-Agent` naming the toolkit, with no user, host or address. |
| Rate | One request at a time, at least 1 s between requests to one host. |
| robots and terms | `robots.txt` is read with `urllib.robotparser` and a disallowed URL is not fetched (`robots-refused`). Terms of use are not machine-checkable; the operator's allow-list (if chosen) is where that judgement is recorded. |
| Library | Standard library only (rule 1.7): `urllib.request` with a custom redirect handler, `ssl`, `ipaddress`, `socket`. |

## 4. Receipts and gates

- Gates today (6.1) are S0, S5, S6 and S8. None covers `evidence.receipts`. Receipts are evidence-stage files like
  the evidence file itself, which no gate covers either.
- Fetching writes only new files in the receipts folder and the ignored cache. It changes no covered file, so it
  **does not un-clear a signed gate**, provided the receipts folder is not listed in any gate's `covers`.
- If an allow-list file is chosen (Question 2), it is a declared file and gate S0 must cover it, as 13.8 does for a
  query plan. `survey-fetch` then needs S0 `CLEARED` (blocking), like `survey-enumerate`.
- A project that lists its receipts folder under a gate's `covers` un-clears that gate on every fetch. The validator
  should warn of that (proposed).

See Question 5.

## 5. Offline reproducibility

- `survey-quotecheck` needs only the receipt file: it re-finds the quotation in `context`. That stays.
- A receipt can be checked without the network for: its id against `url` and `quote`; `quote_fold_sha256` against
  `quote`; its fields and types (`receipt_problem` already does this).
- Where the cached bytes are present, a further offline check is possible: the cache file's SHA-256 equals
  `sha256`, and the context is a substring of the decoded bytes. This is optional and reported, never required,
  because the cache is not committed and may be gone.
- A receipt is a record of one fetch. Re-fetching later may give different bytes; that is a new fact, not a failed
  check (Question 4).

## 6. Privacy (S-8)

- A receipt holds only the thirteen fields. No local path, user name, host name, IP address, proxy, or
  environment value enters any field.
- `reason` is one word from a closed list; exception text is never copied into it, since such text can carry paths
  and addresses.
- `final_url` is the server's URL, with any query part dropped when it differs from the row's (proposed: query
  strings can carry session tokens).
- The `User-Agent` is fixed and generic.
- Tests assert, on every receipt written, that no field contains the test machine's home path or host name.

## 7. What stays refused

- Fetching from any command but `survey-fetch`, or without `--network`.
- Following a redirect to another host; any scheme but `https`; private or loopback addresses.
- Sending credentials or cookies; turning off TLS checks.
- Overwriting or deleting a receipt.
- Writing a `locator`, a `quote` or any evidence cell from fetched text (rule 1.3).
- Reading the cache in any check (13.9).
- Committing the cache.
- Treating `found: true` as a re-find without the reader's own check (13.9).
- The query-plan runner (row S2q); this note does not touch it.

## 8. Test strategy without network in CI

- The fetch layer is one function taking an opener. Tests pass a fake opener that returns canned responses
  (status, headers, body, redirect chain, timeout, TLS error). No socket is opened in CI.
- A test sets `socket.socket` to raise for the whole survey test module, so any accidental real connection fails.
- Cases: found; not found; non-text; too large (streamed past the cap); same-host redirect; cross-host redirect
  refused; scheme refused; private address refused (resolver faked); robots disallow; timeout; existing receipt not
  overwritten; no `--network` is a dry run; receipt id and fold hash match `receipt_id()`; the reader accepts what the
  writer wrote; S-8 field scan.
- An optional live smoke test against one public page runs only by hand, behind an environment variable, and never
  in CI.

## 9. @security's conditions (row S2a, 2026-12-12)

The plan records a **CONDITIONAL PASS to design**: eleven conditions for any network code and three for the offline
parts. Row S2a says the conditions' text "is in this session's record only and is not reproduced in the plans".

**Three offline conditions** (as briefed in row S2a; the full wording is not in the repository):

| # | Brief in S2a | Where it stands |
|---|---|---|
| O1 | "re-finding fold separate from rule 1.10" | met in 5.4 ("Separate comparison fold"); PR 325 |
| O2 | "a splice is reported and never accepted" | met in 5.4 and 13.9; PR 325 |
| O3 | "packets blind" | met by `survey-packets`; PR 325 |

**Eleven network conditions.** None is quoted anywhere in the repository. Each row below is **proposed; not yet
confirmed by @security**. They are this note's reading of what such conditions would require, and are to be
replaced by @security's own text.

| # | Proposed requirement | Section |
|---|---|---|
| N1 | One command fetches, and only with an explicit opt-in flag | 3 |
| N2 | `https` only; TLS verification always on | 3 |
| N3 | No private, loopback or link-local destinations, checked after resolution | 3 |
| N4 | No cross-host redirect; bounded redirect count | 3 |
| N5 | No credentials, cookies or environment proxies; generic User-Agent | 3 |
| N6 | Timeouts and a streamed body size cap | 2, 3 |
| N7 | Only URLs from the evidence file, never from the command line or fetched content | 3 |
| N8 | The fetched page is never committed and never read by a check | 2, 7 |
| N9 | Receipts carry no machine detail (S-8); `reason` from a closed list | 6 |
| N10 | No fetched text ever becomes an evidence cell (rule 1.3); receipts are never overwritten | 7 |
| N11 | CI never touches the network; tests use a fake opener | 8 |

Before code, @security confirms or replaces N1-N11 with its own text (Question 7).

## 10. Questions for the operator

1. **The 191 `locator-missing` errors.** Fetching cannot clear them without a locator. (a) *Recommended:* the
   requester writes a locator for each counted row, then `survey-fetch` supplies receipts; the plan's expectation is
   corrected to say so. (b) Add a contract rule that a row with a `url` and no locator cites a receipt (a new
   contract version; 1.3 still forbids the tool writing the locator). (c) Leave the errors as they are.
2. **Hosts.** (a) *Recommended:* an allow-list file declared in the specification and covered by gate S0;
   `survey-fetch` needs S0 cleared. (b) Any public host, with the address checks of section 3.
3. **A cross-host redirect.** (a) *Recommended:* not followed; the receipt records `redirect-refused` with the
   target, and a person edits the row's `url` if the target is right. (b) Followed when the target host is also
   on the allow-list (only with 2a).
4. **An existing receipt.** (a) *Recommended:* never overwritten; a re-fetch is refused while the file exists, and a
   person deletes it first (S-4 applies). (b) `--refetch` overwrites, with the old receipt's hash printed.
5. **Receipts and gates.** (a) *Recommended:* no gate covers receipts; the validator warns if a gate's `covers` lists
   the receipts folder. (b) A new gate over receipts (a contract change; every fetch un-clears it).
6. **Archive copies (`wayback`).** (a) *Recommended:* not in the first version; the field stays absent. (b) Ask
   the Internet Archive for a copy on request, as a second allow-listed host.
7. **@security's eleven conditions.** (a) *Recommended:* @security restates its eleven conditions in the
   repository (this note or `docs/`), replacing N1-N11, before any code. (b) Accept N1-N11 as written, with
   @security's confirmation recorded in the plan.
8. **The cache.** (a) *Recommended:* `tmp/survey-fetch-cache/`, keyed by body hash, 5 MiB per body. (b) No cache.
