<!-- AGENTTEAMS:BEGIN content v=1 -->
# researchteam — Repository Architecture Map

> **Auto-generated.** Regenerated on every commit that touches the `researchteam` package. Do not edit manually — changes will be overwritten.

- Modules mapped: **26**
- Packages: **3**
- Internal import edges: **51**
- Distinct external dependencies: **1**

---

## Package Dependency Diagram

Inter-package import dependencies (module-level detail in the tables below).

![researchteam package dependency diagram](architecture-graph.svg)

---

## Packages

| Package | Modules | Depends on |
| --- | --- | --- |
| `researchteam` | 20 | `researchteam.referee`, `researchteam.x_discourse` |
| `researchteam.referee` | 4 | — |
| `researchteam.x_discourse` | 2 | `researchteam` |

---

## Module Dependency Diagram

Every module, coloured by package (full adjacency in the table below).

![researchteam module dependencies](architecture-modules.svg)

---

## Module Dependency Table

| Module | Imports (internal) | Imported by |
| --- | --- | --- |
| `researchteam` | — | `researchteam.cli` |
| `researchteam.__main__` | `researchteam.cli` | — |
| `researchteam._adopt` | `researchteam._init_cmd`, `researchteam._manifest`, `researchteam._personalize` | `researchteam._init_cmd` |
| `researchteam._agentteams_provenance` | `researchteam._fetch` | `researchteam._frozen`, `researchteam._update_cmd` |
| `researchteam._doctor_cmd` | `researchteam._drift`, `researchteam._fetch`, `researchteam._frozen`, `researchteam._manifest`, `researchteam._release`, `researchteam._update_cmd`, `researchteam.x_discourse.core` | `researchteam.cli` |
| `researchteam._drift` | `researchteam._personalize`, `researchteam._release` | `researchteam._doctor_cmd`, `researchteam._init_cmd`, `researchteam._update_cmd`, `researchteam.cli` |
| `researchteam._fetch` | — | `researchteam._agentteams_provenance`, `researchteam._doctor_cmd`, `researchteam._init_cmd`, `researchteam._update_cmd`, `researchteam.cli` |
| `researchteam._frozen` | `researchteam._agentteams_provenance` | `researchteam._doctor_cmd`, `researchteam._update_cmd` |
| `researchteam._frozen_snapshot` | — | `researchteam._update_cmd` |
| `researchteam._init_cmd` | `researchteam._adopt`, `researchteam._drift`, `researchteam._fetch`, `researchteam._manifest`, `researchteam._personalize` | `researchteam._adopt`, `researchteam.cli` |
| `researchteam._manifest` | — | `researchteam._adopt`, `researchteam._doctor_cmd`, `researchteam._init_cmd`, `researchteam._personalize`, `researchteam._update_cmd`, `researchteam.cli`, `researchteam.x_discourse.core` |
| `researchteam._notes` | — | `researchteam._update_cmd` |
| `researchteam._personalize` | `researchteam._manifest` | `researchteam._adopt`, `researchteam._drift`, `researchteam._init_cmd`, `researchteam._update_cmd`, `researchteam.cli` |
| `researchteam._release` | — | `researchteam._doctor_cmd`, `researchteam._drift`, `researchteam._term_core_upstream`, `researchteam._update_cmd`, `researchteam.cli` |
| `researchteam._term_core_upstream` | `researchteam._release` | `researchteam._update_cmd` |
| `researchteam._update_cmd` | `researchteam._agentteams_provenance`, `researchteam._drift`, `researchteam._fetch`, `researchteam._frozen`, `researchteam._frozen_snapshot`, `researchteam._manifest`, `researchteam._notes`, `researchteam._personalize`, `researchteam._release`, `researchteam._term_core_upstream` | `researchteam._doctor_cmd`, `researchteam.cli` |
| `researchteam._workflow_sync` | — | `researchteam.cli` |
| `researchteam.cli` | `researchteam`, `researchteam._doctor_cmd`, `researchteam._drift`, `researchteam._fetch`, `researchteam._init_cmd`, `researchteam._manifest`, `researchteam._personalize`, `researchteam._release`, `researchteam._update_cmd`, `researchteam._workflow_sync`, `researchteam.referee._cmd`, `researchteam.x_discourse._cmd` | `researchteam.__main__` |
| `researchteam.referee` | — | — |
| `researchteam.referee._cmd` | `researchteam.referee.core`, `researchteam.referee.run` | `researchteam.cli` |
| `researchteam.referee._index` | `researchteam.referee.core` | — |
| `researchteam.referee.core` | — | `researchteam.referee._cmd`, `researchteam.referee._index`, `researchteam.referee.run` |
| `researchteam.referee.run` | `researchteam.referee.core` | `researchteam.referee._cmd` |
| `researchteam.x_discourse` | `researchteam.x_discourse.core` | — |
| `researchteam.x_discourse._cmd` | `researchteam.x_discourse.core` | `researchteam.cli` |
| `researchteam.x_discourse.core` | `researchteam._manifest` | `researchteam._doctor_cmd`, `researchteam.x_discourse`, `researchteam.x_discourse._cmd` |

---

## External Dependencies

Third-party (non-stdlib) top-level packages imported by the mapped package:

`_fetch`

---

## Diagram Source

<details>
<summary>Mermaid &amp; DOT source for the diagram above</summary>

```mermaid
flowchart LR
    classDef root fill:#e8eefb,stroke:#1b3fa0,color:#000
    classDef sub  fill:#eef6ee,stroke:#3f8f4f,color:#000
    researchteam["researchteam"]
    class researchteam root
    researchteam_referee["researchteam.referee"]
    class researchteam_referee sub
    researchteam_x_discourse["researchteam.x_discourse"]
    class researchteam_x_discourse sub
    researchteam --> researchteam_referee
    researchteam --> researchteam_x_discourse
    researchteam_x_discourse --> researchteam
```

```dot
digraph "researchteam architecture" {
    rankdir=LR;
    node [fontname="Helvetica", fontsize=11, shape=box, style="rounded,filled", fillcolor="#eef6ee"];
    edge [fontsize=9];
    "researchteam" [fillcolor="#e8eefb"];
    "researchteam.referee" [fillcolor="#eef6ee"];
    "researchteam.x_discourse" [fillcolor="#eef6ee"];
    "researchteam" -> "researchteam.referee";
    "researchteam" -> "researchteam.x_discourse";
    "researchteam.x_discourse" -> "researchteam";
}
```

</details>

---

## JSON (module-level)

```json
{
  "root_package": "researchteam",
  "modules": {
    "researchteam": {
      "package": "researchteam",
      "path": "researchteam/__init__.py",
      "is_package": true,
      "imports_internal": [],
      "external": [],
      "repo_local": []
    },
    "researchteam.__main__": {
      "package": "researchteam",
      "path": "researchteam/__main__.py",
      "is_package": false,
      "imports_internal": [
        "researchteam.cli"
      ],
      "external": [],
      "repo_local": []
    },
    "researchteam._adopt": {
      "package": "researchteam",
      "path": "researchteam/_adopt.py",
      "is_package": false,
      "imports_internal": [
        "researchteam._init_cmd",
        "researchteam._manifest",
        "researchteam._personalize"
      ],
      "external": [],
      "repo_local": []
    },
    "researchteam._agentteams_provenance": {
      "package": "researchteam",
      "path": "researchteam/_agentteams_provenance.py",
      "is_package": false,
      "imports_internal": [
        "researchteam._fetch"
      ],
      "external": [
        "_fetch"
      ],
      "repo_local": []
    },
    "researchteam._doctor_cmd": {
      "package": "researchteam",
      "path": "researchteam/_doctor_cmd.py",
      "is_package": false,
      "imports_internal": [
        "researchteam._drift",
        "researchteam._fetch",
        "researchteam._frozen",
        "researchteam._manifest",
        "researchteam._release",
        "researchteam._update_cmd",
        "researchteam.x_discourse.core"
      ],
      "external": [],
      "repo_local": []
    },
    "researchteam._drift": {
      "package": "researchteam",
      "path": "researchteam/_drift.py",
      "is_package": false,
      "imports_internal": [
        "researchteam._personalize",
        "researchteam._release"
      ],
      "external": [],
      "repo_local": []
    },
    "researchteam._fetch": {
      "package": "researchteam",
      "path": "researchteam/_fetch.py",
      "is_package": false,
      "imports_internal": [],
      "external": [],
      "repo_local": []
    },
    "researchteam._frozen": {
      "package": "researchteam",
      "path": "researchteam/_frozen.py",
      "is_package": false,
      "imports_internal": [
        "researchteam._agentteams_provenance"
      ],
      "external": [],
      "repo_local": []
    },
    "researchteam._frozen_snapshot": {
      "package": "researchteam",
      "path": "researchteam/_frozen_snapshot.py",
      "is_package": false,
      "imports_internal": [],
      "external": [],
      "repo_local": []
    },
    "researchteam._init_cmd": {
      "package": "researchteam",
      "path": "researchteam/_init_cmd.py",
      "is_package": false,
      "imports_internal": [
        "researchteam._adopt",
        "researchteam._drift",
        "researchteam._fetch",
        "researchteam._manifest",
        "researchteam._personalize"
      ],
      "external": [],
      "repo_local": []
    },
    "researchteam._manifest": {
      "package": "researchteam",
      "path": "researchteam/_manifest.py",
      "is_package": false,
      "imports_internal": [],
      "external": [],
      "repo_local": []
    },
    "researchteam._notes": {
      "package": "researchteam",
      "path": "researchteam/_notes.py",
      "is_package": false,
      "imports_internal": [],
      "external": [],
      "repo_local": []
    },
    "researchteam._personalize": {
      "package": "researchteam",
      "path": "researchteam/_personalize.py",
      "is_package": false,
      "imports_internal": [
        "researchteam._manifest"
      ],
      "external": [],
      "repo_local": []
    },
    "researchteam._release": {
      "package": "researchteam",
      "path": "researchteam/_release.py",
      "is_package": false,
      "imports_internal": [],
      "external": [],
      "repo_local": []
    },
    "researchteam._term_core_upstream": {
      "package": "researchteam",
      "path": "researchteam/_term_core_upstream.py",
      "is_package": false,
      "imports_internal": [
        "researchteam._release"
      ],
      "external": [],
      "repo_local": []
    },
    "researchteam._update_cmd": {
      "package": "researchteam",
      "path": "researchteam/_update_cmd.py",
      "is_package": false,
      "imports_internal": [
        "researchteam._agentteams_provenance",
        "researchteam._drift",
        "researchteam._fetch",
        "researchteam._frozen",
        "researchteam._frozen_snapshot",
        "researchteam._manifest",
        "researchteam._notes",
        "researchteam._personalize",
        "researchteam._release",
        "researchteam._term_core_upstream"
      ],
      "external": [],
      "repo_local": []
    },
    "researchteam._workflow_sync": {
      "package": "researchteam",
      "path": "researchteam/_workflow_sync.py",
      "is_package": false,
      "imports_internal": [],
      "external": [],
      "repo_local": []
    },
    "researchteam.cli": {
      "package": "researchteam",
      "path": "researchteam/cli.py",
      "is_package": false,
      "imports_internal": [
        "researchteam",
        "researchteam._doctor_cmd",
        "researchteam._drift",
        "researchteam._fetch",
        "researchteam._init_cmd",
        "researchteam._manifest",
        "researchteam._personalize",
        "researchteam._release",
        "researchteam._update_cmd",
        "researchteam._workflow_sync",
        "researchteam.referee._cmd",
        "researchteam.x_discourse._cmd"
      ],
      "external": [],
      "repo_local": []
    },
    "researchteam.referee": {
      "package": "researchteam",
      "path": "researchteam/referee/__init__.py",
      "is_package": true,
      "imports_internal": [],
      "external": [],
      "repo_local": []
    },
    "researchteam.referee._cmd": {
      "package": "researchteam.referee",
      "path": "researchteam/referee/_cmd.py",
      "is_package": false,
      "imports_internal": [
        "researchteam.referee.core",
        "researchteam.referee.run"
      ],
      "external": [],
      "repo_local": []
    },
    "researchteam.referee._index": {
      "package": "researchteam.referee",
      "path": "researchteam/referee/_index.py",
      "is_package": false,
      "imports_internal": [
        "researchteam.referee.core"
      ],
      "external": [],
      "repo_local": []
    },
    "researchteam.referee.core": {
      "package": "researchteam.referee",
      "path": "researchteam/referee/core.py",
      "is_package": false,
      "imports_internal": [],
      "external": [],
      "repo_local": []
    },
    "researchteam.referee.run": {
      "package": "researchteam.referee",
      "path": "researchteam/referee/run.py",
      "is_package": false,
      "imports_internal": [
        "researchteam.referee.core"
      ],
      "external": [],
      "repo_local": []
    },
    "researchteam.x_discourse": {
      "package": "researchteam",
      "path": "researchteam/x_discourse/__init__.py",
      "is_package": true,
      "imports_internal": [
        "researchteam.x_discourse.core"
      ],
      "external": [],
      "repo_local": []
    },
    "researchteam.x_discourse._cmd": {
      "package": "researchteam.x_discourse",
      "path": "researchteam/x_discourse/_cmd.py",
      "is_package": false,
      "imports_internal": [
        "researchteam.x_discourse.core"
      ],
      "external": [],
      "repo_local": []
    },
    "researchteam.x_discourse.core": {
      "package": "researchteam.x_discourse",
      "path": "researchteam/x_discourse/core.py",
      "is_package": false,
      "imports_internal": [
        "researchteam._manifest"
      ],
      "external": [],
      "repo_local": []
    }
  },
  "package_edges": [
    {
      "source": "researchteam",
      "target": "researchteam.referee"
    },
    {
      "source": "researchteam",
      "target": "researchteam.x_discourse"
    },
    {
      "source": "researchteam.x_discourse",
      "target": "researchteam"
    }
  ],
  "module_edges": [
    {
      "source": "researchteam.__main__",
      "target": "researchteam.cli"
    },
    {
      "source": "researchteam._adopt",
      "target": "researchteam._init_cmd"
    },
    {
      "source": "researchteam._adopt",
      "target": "researchteam._manifest"
    },
    {
      "source": "researchteam._adopt",
      "target": "researchteam._personalize"
    },
    {
      "source": "researchteam._agentteams_provenance",
      "target": "researchteam._fetch"
    },
    {
      "source": "researchteam._doctor_cmd",
      "target": "researchteam._drift"
    },
    {
      "source": "researchteam._doctor_cmd",
      "target": "researchteam._fetch"
    },
    {
      "source": "researchteam._doctor_cmd",
      "target": "researchteam._frozen"
    },
    {
      "source": "researchteam._doctor_cmd",
      "target": "researchteam._manifest"
    },
    {
      "source": "researchteam._doctor_cmd",
      "target": "researchteam._release"
    },
    {
      "source": "researchteam._doctor_cmd",
      "target": "researchteam._update_cmd"
    },
    {
      "source": "researchteam._doctor_cmd",
      "target": "researchteam.x_discourse.core"
    },
    {
      "source": "researchteam._drift",
      "target": "researchteam._personalize"
    },
    {
      "source": "researchteam._drift",
      "target": "researchteam._release"
    },
    {
      "source": "researchteam._frozen",
      "target": "researchteam._agentteams_provenance"
    },
    {
      "source": "researchteam._init_cmd",
      "target": "researchteam._adopt"
    },
    {
      "source": "researchteam._init_cmd",
      "target": "researchteam._drift"
    },
    {
      "source": "researchteam._init_cmd",
      "target": "researchteam._fetch"
    },
    {
      "source": "researchteam._init_cmd",
      "target": "researchteam._manifest"
    },
    {
      "source": "researchteam._init_cmd",
      "target": "researchteam._personalize"
    },
    {
      "source": "researchteam._personalize",
      "target": "researchteam._manifest"
    },
    {
      "source": "researchteam._term_core_upstream",
      "target": "researchteam._release"
    },
    {
      "source": "researchteam._update_cmd",
      "target": "researchteam._agentteams_provenance"
    },
    {
      "source": "researchteam._update_cmd",
      "target": "researchteam._drift"
    },
    {
      "source": "researchteam._update_cmd",
      "target": "researchteam._fetch"
    },
    {
      "source": "researchteam._update_cmd",
      "target": "researchteam._frozen"
    },
    {
      "source": "researchteam._update_cmd",
      "target": "researchteam._frozen_snapshot"
    },
    {
      "source": "researchteam._update_cmd",
      "target": "researchteam._manifest"
    },
    {
      "source": "researchteam._update_cmd",
      "target": "researchteam._notes"
    },
    {
      "source": "researchteam._update_cmd",
      "target": "researchteam._personalize"
    },
    {
      "source": "researchteam._update_cmd",
      "target": "researchteam._release"
    },
    {
      "source": "researchteam._update_cmd",
      "target": "researchteam._term_core_upstream"
    },
    {
      "source": "researchteam.cli",
      "target": "researchteam"
    },
    {
      "source": "researchteam.cli",
      "target": "researchteam._doctor_cmd"
    },
    {
      "source": "researchteam.cli",
      "target": "researchteam._drift"
    },
    {
      "source": "researchteam.cli",
      "target": "researchteam._fetch"
    },
    {
      "source": "researchteam.cli",
      "target": "researchteam._init_cmd"
    },
    {
      "source": "researchteam.cli",
      "target": "researchteam._manifest"
    },
    {
      "source": "researchteam.cli",
      "target": "researchteam._personalize"
    },
    {
      "source": "researchteam.cli",
      "target": "researchteam._release"
    },
    {
      "source": "researchteam.cli",
      "target": "researchteam._update_cmd"
    },
    {
      "source": "researchteam.cli",
      "target": "researchteam._workflow_sync"
    },
    {
      "source": "researchteam.cli",
      "target": "researchteam.referee._cmd"
    },
    {
      "source": "researchteam.cli",
      "target": "researchteam.x_discourse._cmd"
    },
    {
      "source": "researchteam.referee._cmd",
      "target": "researchteam.referee.core"
    },
    {
      "source": "researchteam.referee._cmd",
      "target": "researchteam.referee.run"
    },
    {
      "source": "researchteam.referee._index",
      "target": "researchteam.referee.core"
    },
    {
      "source": "researchteam.referee.run",
      "target": "researchteam.referee.core"
    },
    {
      "source": "researchteam.x_discourse",
      "target": "researchteam.x_discourse.core"
    },
    {
      "source": "researchteam.x_discourse._cmd",
      "target": "researchteam.x_discourse.core"
    },
    {
      "source": "researchteam.x_discourse.core",
      "target": "researchteam._manifest"
    }
  ],
  "external_dependencies": [
    "_fetch"
  ],
  "repo_local_dependencies": []
}
```
<!-- AGENTTEAMS:END content -->
