# Referee template catalog: contract

**Status:** draft, version `1.0`, written 2026-11-30 before any code. Schema ids `researchteam.referee-template`
(one template's record), `researchteam.referee-catalog` (the index) and `researchteam.referee-attestation` (the
standing check of one run). The procedure that uses the catalog is `docs/referee-simulation-protocol.md`. The
commands are `researchteam referee lookup`, `register`, `rule`, `harvest`, `attest`, `hash` and `prompt`. Where the code and this contract
differ, the contract is right and the code is corrected.

A *referee template* is a reusable part of a simulated peer review: a procedure, a field's review culture, a
publisher's rules, a journal's standards, a referee persona or a report layout. The catalog holds templates in six
layers. An agent asked for a referee report looks in the catalog first and builds only the layers that are missing.

## 1. Rules that hold everywhere

1. **Look before building.** No referee template is written before `lookup` has run for the journal and its
   result is in the run's plan.
2. **No silent substitution.** `lookup` returns a journal's own L3 template or reports L3 as missing. It never
   returns another journal's.
3. **One writer.** Every write into a store goes through `register`. `harvest` and `researchteam update` write no
   template. `researchteam update` never reads or writes a user store.
4. **Nothing is replaced without an answer, and nothing is lost.** A write that would change an existing template
   stops and asks (section 6). When the answer is to replace, the earlier version is moved to the template's
   `.history/` folder first. No flag skips the question.
5. **Instance material is never a template.** A manuscript, its extracted text, a claims register, a pre-briefing,
   a dossier's findings, a report, an audit and a decision letter belong to one run. `register` refuses a file set
   that contains the instance file names of section 8.
6. **The bundled catalog is public.** It holds no manuscript title, author, result or quotation, no personal
   detail, no local path and no confidential review material. Section 8 says how that is checked.
7. **A manuscript held under a reviewer's confidentiality duty is never reviewed.** Section 7.
8. **Ids** match `^[a-z0-9][a-z0-9-]*$`. A template is named by its layer and id, for example `L3/journal-x`.
9. **A clean check means well-formed and current.** It does not mean a journal's standards are quoted correctly, a
   persona is fair or a template is free of private material. The protocol's audits and the `@security` review are
   for that.

## 2. Layers

| Layer | Holds | Matched by |
|---|---|---|
| `L0` | Core procedure, run-prompt and deviations-log patterns, the single-referee variant | Nothing: applies to every run |
| `L1` | A field's review culture: report form, usual criteria, reporting guidelines, the set of perspectives | `field`, then `subfield` |
| `L2` | A publisher's rules for reviewers: AI policy, confidentiality, data policy, recommendation menu | `publisher` |
| `L3` | One journal's standards: scope and fit gate, process facts, checklist | `issn`, then the normalised journal name |
| `L4` | Referee personas for a field, and a journal's addendum to them | `field`, and `issn` for an addendum |
| `L5` | Layouts: referee report, editor's decision, consolidated report | `article_type`, with a default |

A sibling or cascade venue is listed in its parent journal's L3 record (`siblings`) and matches that template.

## 3. A template

A template is one folder, `<store>/referee/<layer>/<id>/` in a user store and `<layer>/<id>/` in the bundled
catalog, holding its files and one record, `template.json`:

```
{
  "schema": "researchteam.referee-template", "schema_version": "1.0",
  "layer": "L3", "id": "journal-x", "version": 1,
  "title": "...",
  "keys": {                         // only the keys its layer is matched by (section 2)
    "journal"?, "issn"?: [ ... ], "siblings"?: [ { "journal", "issn"?: [ ... ] } ],
    "publisher"?, "field"?, "subfield"?, "article_type"?,
    "review_model"?: "single" | "double" | "open", "venue"?: "journal" | "conference"
  },
  "parents": [ "L2/publisher-y" ],  // templates this one was built from or rests on
  "captures"?: [                    // required for L2 and L3: one entry per fetched page
    { "url", "captured": "YYYY-MM-DD", "state": "live" | "archived", "archive_url"?,
      "retrieved"?: "YYYY-MM-DD", "covers"?: "journals" | "books" | "both" | "unstated" }
  ],
  "files": [ { "path", "sha256" } ] // every other file in the folder, paths relative to it
}
```

- **`register` writes `version` and `files`.** The folder handed to `register` needs only the other fields. Any
  `files` list in it is replaced by the hashes of the files actually there.

- **`captured` and `retrieved`.** `captured` is the date of the page version that was read: the day of the fetch
  for a live page, the archive's capture date for an archived one. `retrieved` is the day it was read, and defaults
  to `captured`. A file built from archived captures says so in its text.
- **Provenance tags in the text.** Each statement in an L2 or L3 file carries one of `[JOURNAL]`, `[PUBLISHER]`,
  `[PROFESSION]` or `[SYN]` (the compiler's own synthesis). A statement not confirmed from a fetched page is marked
  `UNVERIFIED`.
- **Quotations.** An exact policy sentence is short and carries its URL and capture date. The rest is summarised.
  When a publisher's AI policy is stated for books only, the file says so (`covers`).
- **The local provenance record.** In a user store, a second file, `provenance.local.json`, may hold the building
  session, the date and the local paths of the source material. It is never bundled (section 8).
- At load, every file is hashed and compared with `files`. A mismatch, a missing file or an unlisted file is
  reported, and that template is not used until it is registered again.
- **Real files only.** A template folder holds no symbolic link, and neither does a store's path to it. Dot-files
  (a file manager's `.DS_Store`) are not part of a template: they are neither hashed nor copied.
- `provenance.local.json` is written when a template is created or replaced. Registering the same content again
  leaves the stored one as it is.

## 4. Lookup

`researchteam referee lookup` takes the keys: journal name, ISSN, publisher, field and subfield, article type,
review model, and whether the venue is a conference. It reads every store (section 5) and reports, for each layer:

| State | Meaning |
|---|---|
| `found` | One template matches. Its store, version and newest capture date are given |
| `stale` | Found, but its newest capture is older than the freshness window (L2 and L3 only) |
| `missing` | No template matches. This layer is built |
| `collision` | Two stores hold the same layer and id with different content, and no ruling is recorded (section 6) |
| `damaged` | A match failed the hash check of section 3 |

- The freshness window is **90 days**, counted from the newest `retrieved` date: the last day the sources were
  checked. An archived capture can be much older than that, and the result gives both dates, and the oldest
  page version where a template's captures differ. A check dated in the future makes the template stale. The user config can
  change the window (`freshness_days`).
- A `stale` template is *refreshed*: its pages are fetched again, the differences are shown to the user, and the
  new version is registered. It is not rebuilt from nothing.
- The result is printed as text, or as JSON with `--json`, and is copied into the run's plan.
- `review_model` and `venue` are recorded in the query and the result. No layer is matched by them.
- A damaged copy blocks its layer even when another store holds a usable copy: it is repaired or removed first.
- Exit codes: `0` every layer `found`; `1` at least one layer `missing` or `stale`; `2` a `collision` or `damaged`
  template, a standing check that does not hold (with `--run`), or a usage error. A run does not start on exit
  `2`.

## 5. Stores

A *store* is a folder that contains `referee/`. Stores are read in this order:

1. each folder in the environment variable `RESEARCHTEAM_TEMPLATE_PATH` (separated like `PATH`);
2. each folder in `template_path` of the user config, `~/.researchteam/config.json`;
3. the default user store, `~/.researchteam/templates/`;
4. the bundled catalog, inside the installed `researchteam` package.

- The same catalog is found from any working directory and any repository.
- **A store's name in reports** is `~/...` when it is under the home folder, otherwise `store-` and eight
  characters of a hash of its path, and `bundled` for the bundled catalog. A lookup result holds no absolute path,
  so it can be copied into a plan. `rule --winner` takes this name.
- `register` writes to the first user store in the order above. It never writes to the bundled catalog.
- A user store may not be inside a git worktree. `register` refuses such a path. This keeps unreviewed templates out
  of every repository.
- The bundled catalog carries `catalog.json`, an index generated from its records, and `FILES.sha256`, with paths
  relative to the catalog folder. Neither is edited by hand.

## 6. Writing, and the overwrite question

`register` checks the record and the files, then writes the template folder.

- **A new layer and id** is written at `version` 1.
- **The same content** as the existing template is a no-op.
- **Different content** stops the write. `register` shows the differences and asks:
  - *keep* the existing template and discard the new one;
  - *replace* it: the existing folder moves to `.history/v<n>/`, and the new one is written at `version` n+1;
  - *save as a version* under a new id the user gives, leaving the existing one as it is.
- **A collision between stores** (section 4) is settled with `researchteam referee rule <layer>/<id>`, which asks
  which store `lookup` should use. The answer is recorded and applies until either copy changes. Without a
  terminal the agent asks the user and passes `--winner <store>`.
- **The differences end with the content hash of each side.** The hash of the differences therefore binds an
  answer to the exact stored and offered contents, including a file shown only by name. A change to either side
  after the question makes the answer stale.
- **A replace is two renames.** The stored version is whole, in one folder, at every point. An interrupted
  replace leaves `.<id>.old` (the stored version) or `.<id>.staging` (a copy of the new one) beside the template.
  Every later write to that template is refused, with the steps to recover, until it is put right.
- **Without a terminal** (an agent's shell), `register` writes nothing. It prints the differences, the choices and
  the SHA-256 of the differences, and exits `3`. The agent puts the choices to the user in the host's selection
  interface and runs `register` again with `--answer <choice> --diff-sha256 <hash>`. The answer is refused when
  the hash no longer matches.
- Every answer is appended to the store's `rulings.jsonl` with its date, the template, the choice, the hash and
  whether it came from a terminal. The file is written only in a user store outside every repository, and never
  through a symbolic link.

What this guarantees: no command replaces a template without an answer bound to the exact differences shown, and
the earlier version is always kept. What it does not: that an agent asked the user before passing `--answer`, or
that nobody edited a store's files directly. The first rests on the agent's rules and can be audited in
`rulings.jsonl`. The second is caught by the hash check at load.

## 7. The standing check

Before a run, `researchteam referee attest <run-folder>` records `attestation.json`:

```
{
  "schema": "researchteam.referee-attestation", "schema_version": "1.0",
  "manuscript": "submissionDocs/...",  // relative to the run folder
  "manuscript_sha256": "...", "date": "YYYY-MM-DD",
  "status": "own-work" | "authors-permission" | "preprint-or-published" | "under-reviewer-duty" | "unknown",
  "statement": "..."               // the requester's own words
}
```

- The requester, not the agent, gives the status. In a terminal `attest` asks. Without one it writes nothing and
  exits `3`; the agent asks the requester and passes `--status` and `--statement` (their own words).
- An attestation is written once. `attest` refuses to replace one.
- `lookup --run <run-folder>` and the generated launch prompts refuse a run folder with no attestation, with a
  manuscript hash that does not match, or with status `under-reviewer-duty` or `unknown`.
- The attestation is one of the hashed inputs of the run: attest first, then hash. `prompt` refuses when the
  attestation is not among the hashes or has changed.
- The manuscript is not under `reports/` or `audit/`, which are not hashed.
- A run folder is outside every repository or in an ignored path. The run commands refuse any other.
- The check records what the requester declared. It cannot verify it.

## 8. Harvest and the public catalog

`researchteam referee harvest` lists every template in a user store that is not in the bundled catalog at the same
content, and checks each one:

- **Mechanical check.** It fails a template that contains a term of the deny list (compared after Unicode
  normalisation and case folding, with format characters dropped and every run of punctuation or white space
  read as one space, so a term broken across lines, hyphenated or wrapped in emphasis marks is found), an absolute or
  home-relative path (`/a/b`, `~/x`, a drive letter, a network share, `$HOME`, `%USERPROFILE%`, `file:`; the path of a URL
  with its host is not one, but a bare `/section/page` is read as a path), an instance file name (`manuscript.*`, `claims-register.*`, `pre-briefing*`, `attestation.json`, and
  `referee-report.*` or `decision-letter.*` outside L5), or a quotation longer than the limit (300 characters).
  A `provenance.local.json` is reported and left out of any bundled copy.
- **The deny list** is `deny-list.txt` in the first user store, one term per line, kept by the user. `harvest`
  fails closed when it is absent or empty. It is never bundled or used in a test, and a hit is reported by the
  term's place in the list, not by the term. A template's id and file names are printed as they are, and a deny
  term in one of them is a finding.
- **Review.** A template that passes is reviewed by `@security` before it is copied to a working branch. A clean
  mechanical check is not that review.
- **A template that fails** stays in the user store and goes to the operator for a ruling: rewrite, keep local, or
  drop.
- **A template that names a venue of the operator's own runs** goes to the operator before it is pushed.
- `harvest` writes nothing into a store and nothing into a repository. Copying passed templates into the bundled
  catalog is a reviewed change in a pull request.

## 9. Run integrity

- `researchteam referee hash <run-folder>` writes `inputs/hashes.txt`, the SHA-256 of every input, once. It is
  never rewritten. The inputs are every file of the run folder except `reports/`, `audit/`,
  `consolidated-report.md`, `inputs/run-deviations.md` and the hash file itself.
- `hash --verify` lists every input changed, removed or added since, and exits `1` when there is one.
- `researchteam referee prompt <run-folder> <id>` prints the section `## <id>` of `inputs/run-prompts.md`, byte
  for byte. It refuses when the standing check fails, when the inputs were never hashed, or when the prompts file
  is not the one that was hashed. Launch prompts come from this command and are never typed by hand.
- Every run command resolves the run folder to an absolute path and writes only inside it. A run folder holds
  no symbolic link, and `attestation.json` and `inputs/hashes.txt` are created, never written over.

## 10. Exit codes

`0` done. `1` a finding: a missing or stale layer, a changed input, a failed sanitising check, or an attestation
whose status stops the run. `2` a refusal or a usage error. `3` an answer is needed and there is no terminal to
ask in; nothing was written.

## 11. Tests

The fixtures are invented: a journal, a publisher and a field that do not exist, and invented deny terms. Tests
pass the date in, so the freshness window does not make them depend on the day they run. One test checks that
the package-data patterns cover every file of the bundled catalog, and one builds a wheel and reads the catalog
from it where the build tools are installed.
