# Project development guidelines

- Point Drop is free, offline-first and currently targets Linux Mint XFCE X11 amd64. Keep the existing workflow simple and resource requirements low.
- Use small, focused branches and pull requests. Avoid changing tested editing or native cursor logic without a concrete reason and regression tests.
- Run the existing tests via `/usr/bin/python3 -m unittest discover -s tests -v`, build the helper with `sh native/build.sh`, and validate packages using `sh packaging/build-release.sh`.
- Protect local profiles, image content, passwords, credentials and personal cursor collections. Never include these in commits, test artifacts or packages.
- Keep portable formats backward compatible, document limitations, and preserve the ability to restore the original cursor.
- Do not publish releases or change repository visibility without maintainer approval. Do not claim tests were performed on real desktops unless evidence exists.
- Use repository issues for bugs and future platform planning. No automatic update service, subscriptions or unnecessary runtime dependencies.
