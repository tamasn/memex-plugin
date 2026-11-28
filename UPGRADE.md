# Upgrading memex

memex follows semantic versioning, both for the plugin and for the pattern it carries. Each
pattern version's upgrade steps are in `memex/MIGRATIONS.md`.

## Updating the plugin

```bash
claude plugin marketplace update
claude plugin update memex@tamasn
```

On the dev channel, use `memex@tamasn-dev`. A new version takes effect in the next session.

## Updating a spoke

After the plugin updates, open a session in each memex spoke and run `/memex:memex-upgrade`. It
reads the spoke's pattern version and works through the migration entry of each newer version.
