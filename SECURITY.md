# Security policy

Point Drop v1.1.0 is the supported Linux line; archived releases are not maintained separately. Only Linux Mint XFCE on X11 is currently targeted.

## Report a vulnerability

Do not post exploit details, private cursor files, credentials or personal information in public issues. Contact the maintainer privately through GitHub if an established private channel is available. If no private reporting channel is available, open an issue asking for private contact, without disclosing vulnerability details. GitHub private vulnerability reporting should be enabled before public distribution if available.

Include the app version, Linux distribution and desktop session, affected feature, expected and actual behavior, minimal non-personal reproduction steps, and potential impact. Do not test against other users' systems without authorization.

## Security and privacy

Point Drop is designed to operate offline and stores collections under the user's local XDG data directory. Run it as a normal user, never with sudo. Only install builds from a trusted source; check the published SHA-256 manifest for file integrity. Checksums are not signatures. Official release assets carry GitHub artifact attestations tied to the exact source commit. See [verification](docs/RELEASING.md#verify-signed-build-provenance). These are not embedded Debian signatures. The app blocks unused Pillow integer division/modulo operators in its own processes (GHSA-rr9w-vmjp-9cg9); distro files are untouched. SECURITY.json inventories build-host direct dependencies, not all vulnerabilities. Keep OS packages updated. Public users may fork the code, but changes to the official protected branch require maintainer authorization and CI; release tags cannot be rewritten or deleted. No automated test suite certifies the absence of vulnerabilities.
