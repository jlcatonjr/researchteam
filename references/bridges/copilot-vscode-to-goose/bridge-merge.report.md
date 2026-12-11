# Bridge Merge Report

- native team present: .goose/recipes/ holds a NATIVE goose team (agentteams 1.4.0; .goose/recipes/references/build-log.json) inside this bridge target. No bridge mode refreshes it, so it drifts from the canonical team. To refresh it in place (fence-aware, content outside fences preserved): agentteams --description <brief> --framework goose --output .goose/recipes --update --merge --materialize-native. To retire it instead, remove it via @cleanup with @security clearance, leaving the bridge.
- merged: AGENTS.md
- merged: .goosehints
- merged: .goose/README.md
