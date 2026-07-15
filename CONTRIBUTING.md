# Contributing

Create each feature branch from `dev` using the `gopi/<feature>` convention. Never
commit directly to `main`. Keep one feature per branch and add its documentation to
`docs/features/`.

Before requesting review:

1. Run every command in `TESTING.md` that applies to the change.
2. Confirm no secret, workbook, personal dataset, or temporary file is staged.
3. Document behavior, limitations, and security decisions.
4. Use a Conventional Commit message such as `feat: add formula parser`.

Do not begin a subsequent feature until the current feature is reviewed and approved.
