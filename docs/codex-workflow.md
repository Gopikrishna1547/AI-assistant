# Codex Development Workflow

## Git Branch Strategy

* main → Stable releases
* dev → Integration branch
* gopi/* → Feature branches

Never commit directly to main.

Every feature branch starts from dev.

Every feature must include documentation under `docs/features/`.

Use Conventional Commits.

---

## Development Rules

Implement only one feature at a time.

Every feature must include:

* Production-quality implementation
* Tests
* Documentation
* Validation
* Security review
* Suggested Git commit message

Do not begin the next feature until the current one is reviewed and approved.

Never expose secrets or API keys.

Never execute Excel macros or external workbook links.

Never use placeholder implementations for core functionality.

---

## End of Every Feature

At the end of every feature, provide:

* Completed functionality
* Files created or changed
* Tests executed
* Commands used
* Known limitations
* Security considerations
* Suggested Conventional Commit
* Recommended next feature
