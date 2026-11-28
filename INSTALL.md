# Installing memex

memex is distributed through the `tamasn/claude-plugins` marketplace, on two channels:

- **prod**: tagged releases that have passed every release gate. The marketplace is named
  `tamasn`.
- **dev**: every change as soon as it is published, before the release gates run. The marketplace
  is named `tamasn-dev`.

Pick one channel per machine.

## Prod

```bash
claude plugin marketplace add tamasn/claude-plugins
claude plugin install memex@tamasn
```

## Dev

```bash
claude plugin marketplace add tamasn/claude-plugins#dev
claude plugin install memex@tamasn-dev
```

## First steps

Start a new session after installing. Open a session in a new git repository for your memex and
run `/memex:memex-bootstrap`. It seeds the repository in place.
