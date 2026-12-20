# Working on SmokeFire monitor

- Use [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) for every commit. Write a short imperative subject such as `feat(pairing): verify the cloud association` or `test: cover missing readings`. Keep each change focused and include relevant tests.
- Run `uv run --locked python -m unittest -v` before committing. Keep dependencies in `pyproject.toml`, commit lockfile updates and maintain the Makefile shortcuts.
- Update README.md and ROADMAP.md when usage, architecture or milestones change.
- Keep monitoring read-only. Coordinate hardware pairing with the operator and never change cooking parameters. Use synthetic data in tests and keep credentials, raw captures and device identifiers out of Git.
