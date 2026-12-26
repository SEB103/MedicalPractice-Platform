# CI and releases

## What runs now

Every pull request to `master` and every push to it starts these workflows (`.github/workflows/`):

| Workflow | Checks |
|---|---|
| Django backend CI (`backend-ci.yml`) | Lock files, Ruff, `pip-audit`, `check --deploy`, missing migrations, pytest with PostgreSQL, OpenAPI schema up to date |
| Quasar CI and GitHub Pages (`pages.yml`) | `npm audit`, generated API types up to date, vue-tsc, ESLint, Vitest, build; from `master` also publishes the static demo |
| E2E browser tests (`e2e.yml`) | Playwright against Django, PostgreSQL and Quasar with fictional data |
| Deployment images (`deploy-ci.yml`) | Builds both images, starts the server stack, smoke test, go-live check, backup and restore |
| Product scaffold CI (`scaffold-ci.yml`) | Structure, documentation links and images |

GitHub Pages hosts only the static demo, never Django or PostgreSQL.

## Releases

`release.yml` started by hand builds both images and publishes nothing. A tag `vX.Y.Z` publishes them to GHCR
and prints their digests, but only if the tag matches the version in `packaging/product.json` and the
`package.json` files, and `releaseEnabled` is `true` there. It is `false` until a staging server exists.
A server is updated by digest, see [`deployment/README.md`](../deployment/README.md).

## Still open

- Staging server and its smoke test; production only after explicit approval, with a rollback and restore plan.
- The release workflow does not check by itself that the other workflows passed for the tagged commit:
  tag only commits of `master` whose checks are green.
- Vulnerability scan of the finished images.
