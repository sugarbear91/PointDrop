# Release procedure

## Development builds

Open a pull request against main. Linux CI builds a clean committed snapshot, runs regression tests and the helper diagnostic, creates .deb and ZIP installers, a Git bundle, BUILDINFO and SHA-256 manifest. CI stores private review artifacts for 14 days.

On a local full Git clone, install the development dependencies listed in CONTRIBUTING.md and run:

```bash
sh packaging/build-release.sh
```

This creates `dist/vVERSION/` from committed source only; an existing destination is refused. Review payloads for accidental personal data. The Git bundle includes candidate ancestry and reachable version tags. BUILDINFO identifies the source commit; SHA-256 confirms integrity, not digital signature or publisher identity. Local builds are not automatically attested.

## Draft a release

1. Merge an approved version bump and release notes into main after CI succeeds.
2. From GitHub Actions, choose **Prepare release draft**, then **Run workflow** on main. The workflow builds a clean snapshot of that commit, generates signed build provenance for the five assets, verifies hashes and attestations, and creates a draft prerelease. It refuses to overwrite an existing version.
3. Review the draft, exact commit, version, asset hashes and release notes. Do not publish until the desktop acceptance checks are complete and the maintainer approves.
4. Decide whether to retain a prerelease label or publish a stable release. Repository visibility is independent: a release in a private repository is restricted to authorized users.
5. For public distribution, explicitly approve public visibility after reviewing tracked history, issues, identity, security reporting and the signing strategy. Do not assume the release is signed merely because it has checksums.

The draft workflow is manual and only runs on main. It never makes a repository public, silently upgrades installed apps or publishes a release. The publish job uses write access only for creating a draft; ordinary CI remains read-only. Retain the current known-good release for rollback. Use a new version/tag for fixes; do not silently replace published assets.

## Verify signed build provenance

Official future release builds use GitHub artifact attestations (Sigstore) to bind the exact file bytes to this repository, the GitHub-hosted workflow and the source commit. No persistent private signing key is stored here. Existing published installers predate this change and are not retroactively signed; their checksums remain available. Attestations are not an embedded Debian package signature and do not guarantee the code is malware-free.

Install a current GitHub CLI from its official source, authenticate if prompted and download the installer and BUILDINFO from the official release. To verify a future attested release, replace the example filename and SOURCE_COMMIT with the actual installer filename and full commit SHA shown in that release's BUILDINFO (use the release's source tag to independently confirm the SHA):

```bash
gh attestation verify INSTALLER_FILENAME --repo sugarbear91/PointDrop --signer-workflow sugarbear91/PointDrop/.github/workflows/release-draft.yml --source-ref refs/heads/main --source-digest SOURCE_COMMIT --deny-self-hosted-runners
```

Stop if verification fails. Do not treat a matching checksum alone as a signature. For a signing-only test, disable Create a release draft in the manual Prepare release draft workflow. Download the resulting candidate artifact from that run, verify the installer with the same command using its BUILDINFO SHA, and do not label it as a new public version. Publish only tested, attested assets under new version tags. Native package signing would require a separately controlled signing key or APT repository.
