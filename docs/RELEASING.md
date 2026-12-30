# Release procedure

Open a pull request against main. Linux CI builds a clean committed snapshot, runs regression and actual GTK/X11 tests in Xvfb, creates a Debian package, ZIP, Git bundle, BUILDINFO, SECURITY.json dependency inventory and SHA-256 manifest. Candidate artifacts are retained for 14 days.

On a full local clone, install dependencies in CONTRIBUTING.md and invoke:

```bash
sh packaging/build-release.sh
POINTDROP_CI_DESKTOP=1 xvfb-run -a sh packaging/build-release.sh /tmp/pointdrop-desktop-candidate
```

The build only uses committed source; existing destinations are refused. Local builds are not automatically attested. Review payloads for accidental personal data. BUILDINFO identifies the source commit. SECURITY.json records direct build-host runtime dependencies and the process-scoped Pillow mitigation, not a complete vulnerability audit.

## Release workflow

The one-time maintainer-approved v1.1.0 publication runs only on protected main when the merge title starts with Release Linux v1.1.0 and the built version matches exactly. It builds, tests, attests and verifies each asset, then publishes and marks v1.0.0 archived without replacing its files or tag. Ordinary pull-request CI has read-only permission. Later releases use a new version/tag and a separate maintainer decision.

For future builds select **Linux release** in GitHub Actions and run the manual workflow on main. Choose Create a release draft for review, or disable it for a signing-only candidate. This manual path never publishes automatically. Verify the draft and desktop acceptance, then explicitly approve public publication. Do not silently overwrite assets or rewrite existing tags.

## Verify signed build provenance

GitHub artifact attestations bind each exact artifact to this repository, the GitHub-hosted workflow and source commit, using Sigstore. No persistent signing key is stored here. Download the installer and BUILDINFO from the official release. Use the full source SHA from BUILDINFO, independently checking the release tag. With a current GitHub CLI:

```bash
gh attestation verify PointDrop-Linux-v1.1.0-amd64.deb --repo sugarbear91/PointDrop --signer-workflow sugarbear91/PointDrop/.github/workflows/release-draft.yml --source-ref refs/heads/main --source-digest SOURCE_COMMIT --deny-self-hosted-runners
```

Stop on failure. SHA-256 checks integrity, not publisher identity. A GitHub attestation is not an embedded Debian package signature or malware-free certification. Archived releases before attestation are not retroactively signed. Keep distribution packages updated.
