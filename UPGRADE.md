# Upgrading memex

memex follows semantic versioning, both for the plugin and for the pattern it carries. The two are
separate numbers: the plugin's changes with every release, and `CHANGELOG.md` says what changed in
each; the pattern's upgrade steps are in `memex/MIGRATIONS.md`.

## Updating the plugin

```bash
claude plugin marketplace update
claude plugin update memex@tamasn
```

On the dev channel, use `memex@tamasn-dev`. A new version takes effect in the next session.

## Updating a spoke

After the plugin updates, open a session in each memex spoke and run `/memex:memex-upgrade`. It
reads the spoke's pattern version and works through the `memex/MIGRATIONS.md` entries newer than
it: it applies each MAJOR version's steps and offers each MINOR version's. A PATCH version has no
entry.
