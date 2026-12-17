# Design: survey agents, CI check and new-study template (step H)

**Status:** ruled by the operator on 2026-12-16; the rulings are in section 8 (rows S5a and S5 of
`plans/2026-W50/orthodoxllm-survey-toolkit-completion.steps.csv`). `survey-new` and the
commands of sections 3.3 and 5 are built (2026-12-16). No agent file is built, and no workflow or `CLAUDE.md` block
has changed. Step S5a (the final grants and text) is not cleared.

## 1. What step H must deliver

`docs/survey-toolkit.md` section 8 names seven roles and what each may never do. It says their grants, and the hook or
check that enforces each "never", are fixed when the agents are added, with `@security` review. Section 10, step 8
adds the bridge commands in `CLAUDE.md`'s managed block and the CI gate. The plan adds a new-study template.

The aim is that a second topic can start a study without copying another project's `survey/` folder.

## 2. What was found

Checked on 2026-12-16 against agentteams 1.6.1, the pinned version.

1. **agentteams cannot render these roles from the brief today.** A brief's `components` become workstream experts,
   whose tools are `Read, Grep, Glob, Task` (as `.claude/agents/topic-scoping-expert.md` shows). `capabilities` is a
   closed list of three values. An archetype with no agentteams template is accepted but not rendered.
2. **researchteam already ships one agent itself.** `@interpretation-advisor` is a layer-2 managed file with the
   `above-notes` strategy (`researchteam/_manifest.py`). Only its `.github/agents/` file is shipped. This repository
   also has it on the other surfaces, and it is registered in `.github/agents/_build-description.json`.
3. **A tool grant does not limit paths.** agentteams' `agent_policies` does, but its proposal runner refuses without
   the orchestrator-only write policy. Two other controls are possible: a host hook that checks agent and path, and a
   check by the orchestrator, after each agent returns, that only the expected files changed. Section 3.4 adopts the
   second, which works on every surface.
4. **Derived repositories already have an opt-in CI workflow,** `researchteam-validate-derived.yml`, which runs the
   bridge's `validate`. `validate` does not run `survey-validate`. (2026-12-16: it now does, for listed projects.)

5. **agentteams widens an empty grant.** When it renders a Claude agent from a `.github/agents/` source, an empty or
   missing `tools` list becomes `Read, Grep, Glob`, with a warning (`agentteams/frameworks/claude.py`). A coder with no
   tools in its source would therefore be rendered with read access.
6. **agentteams does not render a fetch grant.** No tool name in a `.github/agents/` source maps to Claude's `WebFetch`,
   and `claude.py` calls that deliberate. A render would drop the grant and leave `Read, Grep, Glob`.

Finding 1 conflicts with section 8's "rendered into a derived repository by `agentteams` from the project brief; none
is written by hand". Question Q1 settles it.

## 3. Roles and proposed grants

No survey agent gets a shell or the `Task` tool. Two may fetch web pages (3.6); the others have no network access. The orchestrator runs every `survey-*` command and
saves what the read-only and tool-less roles return.

| Role | Tools | What it produces |
|---|---|---|
| `@study-designer` | Read, Grep, Glob, Edit, Write | the draft specification, codebooks and query plans |
| `@source-enumerator` | Read, Grep, Glob, WebFetch | enumeration rounds, returned as text |
| `@identity-resolver` | Read, Grep, Glob | identity overrides, each with a reason, returned as text |
| `@profiler` | Read, Grep, Glob, WebFetch | evidence rows, returned as text; `survey-rows` checks and merges them |
| `@position-coder` | none | one coding pass, returned as text |
| `@adjudicator` | none | adjudications, returned as text |
| `@results-writer` | Read, Grep, Glob, Edit, Write | the report, from the rollup |

Only the two roles that write prose or a draft can write files. The profiler then cannot write a codes file at all.
The cost is that more text passes through the orchestrator.

### 3.1 What a surface can enforce

| Surface | A coder without file access | Basis |
|---|---|---|
| Claude | yes, with `tools: []` or an empty `tools:` line; **no** if the line is missing | tested 2026-12-16 on hand-written files, below; a file rendered by agentteams 1.6.1 fails (finding 5) |
| Copilot | not known; with no `tools` key, agentteams' adapter supplies a default list | agentteams 1.6.1 code; no live test |
| Codex | no; its role gate always allows a spawned agent the read tools | agentteams 1.6.1 code; no live test |
| Grok | not known | not examined |
| Goose | no, as a delegate; it gets the delegating session's extensions unless they are narrowed | agentteams 1.6.1 code and `.goose/recipes/interpretation-advisor.yaml`; no live test |

**The Claude test.** Four throwaway agents were asked to open a file holding a known phrase (Claude Code 2.1.347, one
run each, file access only). With no `tools:` line the agent read the file. With `tools: []`, and with an empty `tools:` line, the agent
made no tool call and said it had no file tool. With a list naming only an unknown tool, the agent did not start. 
A lost `tools:` line therefore fails open. The build adds two checks:

- an automated test that every coder and adjudicator file, as `researchteam update` and `materialize` leave it, has an
  explicit empty grant;
- the live test above, run on those same files, repeated before each release that changes these files and extended to MCP tools, skills and
  tools that start other agents.

On Codex in this repository, the grants also differ: the orchestrator-only policy denies spawned agents
the Write tool, so `@study-designer` and `@results-writer` return text there.

### 3.2 What this does and does not prove about blindness

Taking the file tools away stops a coder from opening the other pass, the notes or the rollup. It does not prove that
a pass was blind:

- the orchestrator carries both passes, and the rule that it must not pass one to the other is an instruction;
- a host can add context that nobody asked for, such as `CLAUDE.md` or recent commit messages;
- a packet carries each evidence row's `note`, `audit` and `reporter`;
- nothing compares the codes file that the orchestrator saves with what the coder returned.

Each pass therefore starts in a fresh context, and its raw reply is saved beside the codes file.

### 3.3 Limits of the first version

- **Sources.** The toolkit keeps no cache of web pages, so a page read today may differ when the quotation is checked
  again. `survey-fetch` receipts stay the record.
- **Large studies.** `survey-packets` writes one file for all remaining units, which may not fit in one prompt. The
  build adds a way to split it. (Built 2026-12-16: `--parts N`.)
- **Codebook.** A packet does not hold the codebook, so the orchestrator passes both.
- **Adjudication.** No command builds an adjudicator's packet. The build adds one or the role waits.
  (Built 2026-12-16: `survey-packets --adjudicate`.)
- **Author studies.** `survey-packets` refuses them, so the coders serve passage and work studies only.

### 3.4 Controls that apply to every role

- **Changed files.** Either writing role could change any file it can reach: codes, the rollup, the ledger, an agent
  file or `CLAUDE.md`. Before each run the orchestrator records the state of the repository and names the files the
  role may change. Afterwards it compares, and rejects the run if anything else changed. This finds a wrong write; it
  does not prevent one. The comparison covers ignored files too. It cannot see a write outside the repository, and
  rejecting a run never discards another session's changes.
- **Outside text is data.** Evidence, quotations, notes and every agent's reply can carry text written to steer a
  reader. The agents and the orchestrator save and check that text and never follow an instruction in it. This matters
  most for the orchestrator, which has a shell. Each agent file says so.
- **Reading.** The roles with Read, Grep and Glob can open the codes, the rollup and any secret kept in the repository.
  For `@profiler` that could bias which evidence it picks. Nothing enforces otherwise today; its file tells it not to
  open them.

### 3.5 How the files reach a derived repository

- researchteam ships two managed files for each role: the `.github/agents/` source and the Claude file.
- The coders and the adjudicator wait for an agentteams release that keeps an explicit empty grant. Without it, the next
  render would give them read access. `@study-designer`, `@identity-resolver` and `@results-writer` need no change there.
- `@source-enumerator` and `@profiler` need a way to carry `WebFetch` through a render (finding 6). agentteams may
  decline, since the limit is deliberate. They ship first without the grant and work only
  from texts already in the repository. The grant is added once S5w has settled 3.6 and a route exists. The orchestrator
  does not fetch pages for them: it has a shell, and ruling Q3 does not cover it.
- (2026-12-16: the request to agentteams bounced on the bus and is now its issue #808; plan row S5u.)
- The roster (`.github/agents/_build-description.json`) is not shipped. The build has to add the entries in a derived
  repository, and how it does so is part of the S5a review. Until then a derived orchestrator may not list the roles.
- The same review settles how the orchestrator's file gets the text that Q2(a) and section 3.4 need.

### 3.6 Fetching web pages

The operator allowed `@source-enumerator` and `@profiler` to fetch pages (Q3). Both also read local files, which brings
two risks: a page can carry instructions, and an agent steered by one could send local text out in a web address.
Neither role has Write or a shell, which limits what such a page could change. Plan row S5w must settle, before
either role gets the grant:

- that an agent fetches only in a version 2 study that declares `fetch_hosts`, and only while gate S0, which covers that
  list, is `CLEARED`, as for `survey-fetch`;
- which safeguards an agent's fetch must meet. SN-1 to SN-14 bind the toolkit's own code (address checks, redirects to
  another host, credentials, limits, `robots.txt`), not a host's `WebFetch`; redirects and `robots.txt` at least;
- how fetching is held to the study's `fetch_hosts` list (contract 13.10) on each surface, by a host permission rule or
  by some other means; a surface that cannot hold it does not get the grant;
- whether a role that fetches may also read the whole repository, or only the study's folder;
- that a fetched page is data (3.4), and that a quotation from it counts only once `survey-fetch` has made a receipt and
  `survey-quotecheck` has found it there;
- a test that a page outside the list is refused.

The grant covers fetching a known address, not a search engine.

## 4. What enforces each "never"

| Role | Never | Enforced by | Gap |
|---|---|---|---|
| `@study-designer` | signs | the operator's key, which no agent holds | it has Write, so it could add a key and approver of its own; the changed-files check (3.4) and review of the ledger folder are the controls |
| | edits a gated file without saying so | `survey-status` shows the changed manifest | someone must run it; only `blocking` gates refuse a stage, `build-only` ones do not |
| `@source-enumerator` | declares saturation | `survey-enumerate` reports the stopping rule; no Write | prose is not checked, and a well-formed hand edit of the log by anyone is not detected |
| | adds to the frame outside the log | the frame-change log check (4.4); no Write | the check runs only in `survey-frame`, on the frame about to be written; it does not find who made a logged change |
| `@source-enumerator`, `@profiler` | follow a fetched page, or send local text out (added by this design) | no Write, no shell | not yet granted; open until S5w settles 3.6 |
| `@identity-resolver` | links on a name match alone | each override row carries a `reason` | no tool can judge whether the reason is a good one |
| `@profiler` | codes | no Write | it could put a judgement in a row's `note`, and it can read the codes |
| | writes a quotation it did not read | `survey-quotecheck` re-finds each quotation | only when that command is run; a true quotation copied from elsewhere passes |
| `@position-coder` | sees the other pass, the notes or the rollup | no tools | section 3.2; Claude only until the other surfaces are tested |
| `@adjudicator` | changes an agreed code | the check `adjudication-agreed` (`scripts/survey/survey_codes.py`) | only when run; it compares the passes as saved, so it misses a pass altered before saving |
| `@results-writer` | states a result not in the rollup | nothing today | the largest gap; it also has Write, so only the changed-files check (3.4) finds a changed code or rollup; its file says so, and a check is not scheduled (section 10) |

## 5. Commands and CI

- **Bridge commands.** They exist already. The managed block of `CLAUDE.md` gets one short rule that names the toolkit
  and points to `docs/survey-toolkit.md` and the bridge's `help`, both of which a derived repository has.
- **CI.** The bridge's `validate` runs `survey-validate` on each project listed for it, whose specification is
  `Projects/<project>/study.json`. It prints how many studies it checked, so that checking none is visible. Errors
  fail the build. It also runs `survey-status` to print gate states, which never fail it (section 7 of the contract).
  No workflow file changes. (Built 2026-12-16: `survey_validate` in `.researchteam`.) It does not re-find quotations; `survey-quotecheck` stays a separate step.

## 6. The new-study template

A command, `survey-new <project> --unit passage|work|author --ledger <path>`, writes `Projects/<project>/study.json`
in status `draft` with `schema_version` `"2"`, and the folders it names, each with a placeholder file so that git keeps
them. It refuses if the study exists.

`survey-validate` counts a missing or incomplete ledger as an error, for a draft too. A new study therefore needs a
ledger with a verify key and an approver. The command **requires an existing ledger and never creates or copies a key
or an approver**, because those are trust roots that change only by a reviewed pull request. Given such a ledger, its
output passes `survey-validate` without edits, and a test holds it to that for each unit kind.

It refuses a ledger that fails the existing ledger checks, writes nothing in the ledger folder, and refuses a symbolic
link in its output path.

It must prevent the six structural errors the requester met on its second study. The requester confirmed on 2026-12-16
that they fall under three rules, each with an id in `scripts/survey/survey_spec.py`:

- `period-bucketer` (1 error): a period attribute given a bucket table. The template shows a period attribute with
  `{"kind": "period"}`.
- `match-missing-flags` (1): a flags attribute without `"match": "all"`. The template shows one that has it.
- `not-covered-s0` (4): a bucket table that gate S0 does not cover. The template lists under S0 every file the
  validator requires there (plug-ins, bucket tables, vocabulary and stop-words files, query plans), and no row file.
  A draft may name files that do not exist yet, but this rule still applies to it.

The test adds each error to a fresh template and checks that the validator reports it.

## 7. Build order

1. The rulings of section 8 (done), and the contract amendment that records them.
2. `survey-new`, as its own plan row. It touches no agent file and need not wait for the agentteams pin.
3. The `validate` change, a way to split a packet, and a command for the adjudicator's packet, as a second row. The
   adjudicator is not shipped before that command exists.
4. `@security` clears the final grants and text (S5a), naming each `.github/agents/` and Claude agent file, `.claude/CLAUDE.md` and
   `CLAUDE.md`.
5. The agent files and their roster entries, after the next agentteams pin. The coders and the adjudicator also need
   that pin to keep an empty grant, and the fetch grant needs the route of 3.5; the other roles wait only so that only one render is open at a time.
   This hub holds the source files, so its own surfaces and `tests/test_roster_equality.py` change too.
6. The tests of sections 3.1 and 3.6, the live ones on each supported surface, then the merge.

## 8. Questions and rulings

**Rulings (operator, in the picker, 2026-12-16).** Q1: (a), researchteam ships the files. Q2: (a), coding on Claude only
at first. Q3: **(b), fetching is allowed**; the note had recommended (a). Q4: (a), two settings. The contract's sentence
"none is written by hand" is amended with the first build step.

**Q1. Who ships the agent files?**
- (a) researchteam, as layer-2 managed files, as `@interpretation-advisor` is today. **Recommended.** Three roles work
  with today's agentteams, two more do without their fetch grant, and the coders and the adjudicator wait for a fix (3.5). It departs from the contract's
  "none is written by hand", so this ruling would replace that sentence. A derived repository whose roster includes added agents keeps its Codex files frozen.
- (b) agentteams, after a request upstream. It follows the contract as written, but waits for another repository.
- (c) No new agents. Existing agents do the work, and coders can read files.

**Q2. Which surfaces are supported at first?**
- (a) Coding runs on Claude only, where the test passes. **Recommended.** In this repository the files exist on
  every surface, because its roster test requires that; a derived repository gets the two of section 3.5. On a
  surface that has not passed the test, the coder and adjudicator files say that the role is not supported there and that it must refuse to code. That refusal is an instruction, so
  the orchestrator's file also says not to start those roles there. A surface is added when it passes the same test.
- (b) Coding runs on every surface, and passes made where files cannot be withheld are marked "not blind". Those passes
  do not meet the contract's rule that a coder never sees the other pass.

**Q3. Network access.**
- (a) None: the agents serve studies whose texts are in the repository. **Recommended** for the first version.
- (b) A fetch grant for `@source-enumerator` and `@profiler`. Web pages can carry hostile instructions, so this needs a
  wider `@security` review.

**Q4. Opting in.**
- (a) Two settings in `.researchteam`: one for the agents, and a list of projects for the CI check. **Recommended:** a
  repository can have the agents without its older studies turning CI red. A study with plug-in evidence always fails
  `survey-validate` today.
- (b) One setting for both.
- (c) Every scholarly repository gets both.

## 9. Settled here as defaults

- **Grants** are those of section 3. The alternative, Write for the enumerator, resolver and profiler, loses two limits.
- **Coders A and B** are one definition run twice in fresh contexts. The contract already treats them as one role.
- **The template is a command,** not a static folder, so that a test keeps it valid when the specification changes.
- **`@results-writer` ships with its gap stated** in its own file.

## 10. Not in this step

A check of a report's numbers against the rollup; agents for the explorer or the review page; any other change to
contract version 1. This step does change it in two ways: new commands and options, recorded by status note as before;
and the sentence that Q1(a) replaces, which needs an amendment by operator ruling, as in 5.4.
