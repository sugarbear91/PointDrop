# Point Drop Browser Studio

Run the Linux edition once on a computer you control, then open its virtual desktop from a web browser. It works with Docker Engine and Compose on a Linux host or Docker Desktop in Linux container mode on a Mac or Windows host. The initial CI target is Linux amd64. Other architectures need testing.

This is a private, single-user editing session. It shares the same cursor library across browser sessions. Closing a browser tab does not close the editor. Cursor changes and click animations apply inside the virtual X11 desktop. They cannot change the real Windows, Mac or Linux pointer on the client computer. Export a Point Drop package to use in the native edition.

## Start on your computer or server

Install Docker and the Compose plugin from [Docker's official instructions](https://docs.docker.com/engine/install/) or [Docker Desktop](https://docs.docker.com/desktop/). Keep the host powered on for remote access.

```bash
git clone https://github.com/sugarbear91/PointDrop.git
cd PointDrop
docker compose up -d --build --wait
```

On the host, open [Point Drop Browser Studio](http://127.0.0.1:6080/vnc.html?autoconnect=true&resize=scale). Click Connect if prompted. The v1.1.0 GTK editor (keep/remove cutouts and the 128-frame reactive queue) runs inside the virtual display.

## Access from another computer

The browser endpoint is intentionally bound to loopback. The web session itself has no login or encryption and anyone who reaches it can control the editor. Never publish port 6080 or 5900 to the Internet or a shared LAN. Do not mount the host display, give the container privileged mode or mount the Docker socket.

On a remote computer with SSH access to the host, open a terminal and run (replace the example username and hostname):

```bash
ssh -N -L 6080:127.0.0.1:6080 YOUR_USER@YOUR_SERVER
```

Keep that terminal open and use the same local browser URL above. SSH authenticates and encrypts the connection. For access when away from home, use an existing private VPN or other authenticated private path to the SSH server. Do not forward the browser port on your router. A browser without an SSH client can use an existing authenticated HTTPS reverse proxy or private VPN web proxy configured by your server administrator. Do not start a public share.

## Move pictures and cursor packages

The browser displays a remote desktop; the file chooser sees the server's files. Put imported photos in the `Exchange` folder. Export packages there as well.

On the Docker host, copy a file into the container (use a simple filename):

```bash
docker compose exec -T studio sh -c 'cat > "$HOME/Exchange/photo.png"' < photo.png
```

Export a cursor there as `my-cursor.pdrop`, then retrieve it on the Docker host:

```bash
docker compose exec -T studio cat /home/pointdrop/Exchange/my-cursor.pdrop > my-cursor.pdrop
```

For remote computers, use SCP/SFTP to transfer files between your computer and the host first. For example, `scp photo.png YOUR_USER@YOUR_SERVER:~/photo.png`. On the host, run the import command using `~/photo.png`. Reverse this for exports. Never execute files from Exchange.

## Save, stop and upgrade

The named volume `studio-home` retains the cursor collection, settings and Exchange folder. The container runs as UID 10001, without root capabilities. It has no host home-directory mount. Keep the GitHub project updated and rebuild regularly for security updates.

```bash
docker compose ps
docker compose logs -f studio
docker compose stop
docker compose start
```

Before upgrading, export important artwork as a portable collection. Stop the container and back up the entire named volume to a private location.

```bash
docker compose stop
docker compose run --rm --no-deps -T --entrypoint tar studio -czf - -C /home/pointdrop . > pointdrop-backup.tar.gz
git pull --ff-only
docker compose up -d --build --wait
```

Do not use `docker compose down -v` unless intentionally deleting your collection. Keep backups private.

## Troubleshooting

- If the connection fails, run `docker compose ps` and `docker compose logs studio` on the host. Check the SSH tunnel.
- If the app is closed, restart the service using `docker compose restart studio`. Saved artwork remains.
- A different browser or computer reconnects to the same desktop. Avoid simultaneous editors.
- The smoke workflow checks the live editor window, HTTP and VNC endpoints, non-root execution and volume persistence. Real browser interactions and reactive cursor playback still require hands-on testing.
