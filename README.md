<p align="center">
  <img src="./logo.png" alt="papertrail" width="512" />
  <br />
  <!-- repo-tagline:start -->
  <strong>🧾 Sort documents into sidecar-backed order 🧾</strong>
  <!-- repo-tagline:end -->
</p>

<p align="center">
  <a href="https://github.com/tsilva/papertrail/actions/workflows/ci.yml?query=branch%3Amain"><img src="https://img.shields.io/github/actions/workflow/status/tsilva/papertrail/ci.yml?branch=main&amp;label=CI" alt="CI workflow status on main" /></a>
  <a href="https://github.com/tsilva/papertrail/releases/latest"><img src="https://img.shields.io/github/v/release/tsilva/papertrail?label=Release" alt="Latest GitHub release" /></a>
  <a href="https://github.com/tsilva/papertrail/blob/main/pyproject.toml"><img src="https://img.shields.io/badge/Python-%E2%89%A53.12-blue" alt="Python 3.12 or newer" /></a>
  <a href="https://github.com/tsilva/papertrail/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue" alt="MIT license" /></a>
</p>

Papertrail organizes documents into a processed collection with JSON sidecars.
It classifies PDFs and other supported files, derives filenames from the
recorded metadata, and can verify hashes or repair names.

## Quickstart

Use Python 3.12+, uv, and a configured local AgentBridge with Codex access.
Follow the [profile setup](docs/papertrail-guide.md#install), then run:

```bash
papertrail --profile personal pipeline
```

Check the processed directory for documents and their sidecars. Put live
documents and profiles outside the repository.

[Papertrail setup and operator reference](docs/papertrail-guide.md).

## License

[MIT License](LICENSE).
