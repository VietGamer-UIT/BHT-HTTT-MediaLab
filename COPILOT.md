# MediaLab — GitHub Copilot Adapter

Follow `AGENTS.md` for the shared repository contract. Load only the relevant
pipeline manifest, director skill, implementation, schema and tests for the
current task. Do not load the full `AGENT_GUIDE.md` or every skill by default;
consult its relevant headings on demand.

For any AI/media provider or billable operation, read
`skills/meta/local-first-budget.md`: default external spend is USD 0.00 under
CAP mode; no cloud/paid fallback without explicit approval and a scoped budget.
Publication requires a separate human approval gate.
