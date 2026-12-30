# Linux release testing and remaining gates

Target: Linux Mint XFCE, X11, amd64; other platforms are separate projects.

## Development validation

Build candidate assets from a clean Git checkout: `sh packaging/build-release.sh`. An existing destination is refused, and a failed build does not publish an output directory. The script needs zip/unzip, Git with full history, existing native/Python development dependencies and dpkg-deb. Pull-request CI stores candidate artifacts for review. The approved v1.1.0 release workflow rebuilds, tests and attests the exact protected main commit. Verify the BUILDINFO source commit and hashes before distributing. See [beta acceptance checklist](BETA-TEST-CHECKLIST.md).

- Run all Python unit tests, including malformed imports, transaction failures, native-library decoding, simulated X11 state changes, and distribution diagnostics. Run actual GTK/X11 tests via Xvfb with POINTDROP_CI_DESKTOP=1; check cutouts, frame operations, 128 frames, all 16 roles, native loop and persistence after editor closure.
- Build the C helper with stack protection, PIE and full RELRO. Inspect ELF symbol requirements and verify the helper self-test.
- Build the Debian package and ZIP from tracked source plus the compiled helper. Check payload file lists for unexpected content, validate the desktop entry, and verify archive integrity.
- Use an isolated temporary dpkg root and user namespace, if available, to install the prior release, upgrade to the new release, verify files and remove it. In that empty package database only, dependency requirements may be bypassed to test the package file lifecycle. Never bypass dependencies on a user's real machine. This is not an APT dependency-resolution test or a complete operating-system installation.
- Exercise the ZIP install/upgrade/uninstall path with a disposable HOME and XDG directories. Confirm first install contains no personal collection and a synthetic collection survives upgrade/removal.
- Generate SHA-256 checksums for the release artifacts. Checksums are not signatures.

## Physical Mint acceptance (separate from automated release checks)

1. On a clean Mint XFCE X11 laptop or VM, install the .deb using APT with its normal dependency resolution. Launch without sudo.
2. Run `pointdrop --doctor` and confirm all checks pass.
3. Verify a fresh collection is empty, import an image, save a cursor, apply it, and restore the original.
4. Verify the three portable file types and Open With behavior.
5. Upgrade an existing older Point Drop installation. Check saved items, revisions, roles, and reactive frame data.
6. Stop reactive, restore the original cursor, close the app, remove the Debian package, and reinstall. The personal library should survive.
7. Launch twice; verify the second instance is rejected, then close and reopen. Check that the restore command refuses to run while the editor is open. Test a new normal-sized cursor, reactive held cursor, and oversized cursor; document any border flicker.
8. Check the target system's installed library security updates using its package manager/security advisories. The release inventory records direct build-host dependency versions; the diagnostic cannot certify dependency vulnerability status.
9. Verify the official GitHub release provenance and supported Mint/X11 target.

A fresh system can require internet for dependencies; the application runs offline once installed. No telemetry or public network services are introduced by this release.
