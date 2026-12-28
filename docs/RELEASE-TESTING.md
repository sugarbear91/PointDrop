# Linux release testing and remaining gates

Target: Linux Mint XFCE, X11, amd64; other platforms are separate projects.

## Development validation

Build candidate assets from a clean Git checkout: `sh packaging/build-release.sh`. An existing destination is refused, and a failed build does not publish an output directory. The script needs zip/unzip, Git with full history, existing native/Python development dependencies and dpkg-deb. CI stores build artifacts for review rather than publishing automatically. Verify the BUILDINFO source commit and hashes before distributing. See [beta acceptance checklist](BETA-TEST-CHECKLIST.md).

- Run all Python unit tests, including malformed imports, transaction failures, native-library decoding, simulated X11 state changes, and distribution diagnostics.
- Build the C helper with stack protection, PIE and full RELRO. Inspect ELF symbol requirements and verify the helper self-test.
- Build the Debian package and ZIP from tracked source plus the compiled helper. Check payload file lists for unexpected content, validate the desktop entry, and verify archive integrity.
- Use an isolated temporary dpkg root and user namespace, if available, to install the prior release, upgrade to the new release, verify files and remove it. In that empty package database only, dependency requirements may be bypassed to test the package file lifecycle. Never bypass dependencies on a user's real machine. This is not an APT dependency-resolution test or a complete operating-system installation.
- Exercise the ZIP install/upgrade/uninstall path with a disposable HOME and XDG directories. Confirm first install contains no personal collection and a synthetic collection survives upgrade/removal.
- Generate SHA-256 checksums for the release artifacts. Checksums are not signatures.

## Required on Mint before a stable release

1. On a clean Mint XFCE X11 laptop or VM, install the .deb using APT with its normal dependency resolution. Launch without sudo.
2. Run `pointdrop --doctor` and confirm all checks pass.
3. Verify a fresh collection is empty, import an image, save a cursor, apply it, and restore the original.
4. Verify the three portable file types and Open With behavior.
5. Upgrade an existing older Point Drop installation. Check saved items, revisions, roles, and reactive frame data.
6. Stop reactive, restore the original cursor, close the app, remove the Debian package, and reinstall. The personal library should survive.
7. Launch twice; verify the second instance is rejected, then close and reopen. Check that the restore command refuses to run while the editor is open. Test a new normal-sized cursor, reactive held cursor, and oversized cursor; document any border flicker.
8. Check the target system's installed library security updates using its package manager/security advisories. This development environment lacks a normal system package database; the diagnostic cannot certify dependency vulnerability status.
9. Publish only after selecting a trusted public hosting location, release identity/signing strategy, and supported Mint release(s).

A fresh system can require internet for dependencies; the application runs offline once installed. No telemetry or public network services are introduced by this release.
