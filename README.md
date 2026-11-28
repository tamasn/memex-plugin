# memex

memex is a Claude Code plugin for building a **memex**: a personal knowledge base in a git
repository that an agent operates. It is named after Vannevar Bush's "As We May Think" (1945).

A memex captures two things together: what you know, and the processes you used to learn it.
During a conversation the agent decides which stored knowledge and which processes are relevant,
pulls them into context, and applies them to the problem at hand. The pattern keeps three things
apart: instructions, capabilities and accumulated data. Each can then be referenced and reused on
its own.

This repository holds the canonical pattern (its design, decision record and migrations) and the
skills that apply it. Each memex built from it is called a spoke.

## Skills

- `/memex:memex-bootstrap` seeds a new spoke from the canonical pattern.
- `/memex:memex-upgrade` brings a spoke up to a newer pattern version.
- `/memex:memex-audit` surveys a spoke for structure worth generalizing into the pattern.
  It changes nothing.
- `/memex:memex-generalize` folds an approved candidate into the pattern. It is for whoever
  maintains a source checkout of the pattern.

## Requirements

Claude Code, git and `python3`. The guards use `jq` when it is installed.

## Install

See [INSTALL.md](INSTALL.md). To upgrade, see [UPGRADE.md](UPGRADE.md). To contribute, see
[CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT. See [LICENSE](LICENSE).
