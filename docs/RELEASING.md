# Release procedure

## Development builds

Open a pull request against main. Linux CI builds a clean committed snapshot, runs regression tests and the helper diagnostic, creates .deb and ZIP installers, a Git bundle, BUILDINFO and SHA-256 manifest. CI stores private review artifacts for 14 days.

On a local full Git clone, install the development dependencies listed in CONTRIBUTING.md and run:

```bash
sh packaging/build-release.sh
```

This creates `dist/vVERSION/` from committed source only; an existing destination is refused. Review payloads for accidental personal data. The Git bundle includes candidate ancestry and reachable version tags. BUILDINFO identifies the source commit; SHA-256 confirms integrity, not digital signature or publisher identity.

## Draft a release

1. Merge an approved version bump and release notes into main after CI succeeds.
2. From GitHub Actions, choose **Prepare release draft**, then **Run workflow** on main. The workflow builds a clean snapshot of that commit, verifies hashes and creates a draft prerelease with the five assets. It refuses to overwrite an existing version.
3. Review the draft, exact commit, version, asset hashes and release notes. Do not publish until the desktop acceptance checks are complete and the maintainer approves.
4. Decide whether to retain a prerelease label or publish a stable release. Repository visibility is independent: a release in a private repository is restricted to authorized users.
5. For public distribution, explicitly approve public visibility after reviewing tracked history, issues, identity, security reporting and the signing strategy. Do not assume the release is signed merely because it has checksums.

The draft workflow is manual and only runs on main. It never makes a repository public, silently upgrades installed apps or publishes a release. The publish job uses write access only for creating a draft; ordinary CI remains read-only. Retain the current known-good release for rollback. Use a new version/tag for fixes; do not silently replace published assets.
