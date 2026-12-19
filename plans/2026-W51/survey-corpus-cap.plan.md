# Raise the query-plan corpus cap to 4 GiB

A derived repository's text store holds 1.5 GiB, so `survey-queryplan` refused every run on it. The old total cap of
1 GiB was the tool's own choice, not a ruling.

1. Raise `MAX_CORPUS_BYTES` to 4 GiB. A run over the cap is still refused, never truncated.
2. `survey-validate` gives a note when a study with a JSON query plan has a larger store, before gate S0 is signed.
3. Security review, code review and conflict audit on the head that is merged.
4. Merge after the operator's answer naming the pull request and head, then tell the requesting repository.

Pull request: #395.
