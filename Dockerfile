FROM ubuntu:24.04 AS build
RUN apt-get update && apt-get install -y --no-install-recommends build-essential libx11-dev libxfixes-dev libxcursor-dev && rm -rf /var/lib/apt/lists/*
WORKDIR /src
COPY native/ native/
RUN mkdir -p pointdrop && sh native/build.sh

FROM ubuntu:24.04
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 python3-gi python3-gi-cairo python3-pil gir1.2-gtk-3.0 \
    libx11-6 libxfixes3 libxcursor1 xfconf xfce4-settings dbus-x11 \
    openbox xvfb xauth x11-utils xdotool x11vnc novnc websockify \
    adwaita-icon-theme fonts-dejavu-core ca-certificates librsvg2-common shared-mime-info \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 10001 --shell /bin/bash pointdrop \
    && install -d -o pointdrop -g pointdrop -m 0700 /home/pointdrop/Exchange
WORKDIR /opt/pointdrop
COPY pointdrop/ pointdrop/
COPY --from=build /src/pointdrop/pointdrop-reactive pointdrop/pointdrop-reactive
COPY launch.sh LICENSE ./
COPY container/start.sh container/health.py container/
ENV HOME=/home/pointdrop DISPLAY=:99 XAUTHORITY=/tmp/pointdrop.Xauthority XDG_SESSION_TYPE=x11 PYTHONDONTWRITEBYTECODE=1
USER pointdrop
RUN sh launch.sh --check-install
EXPOSE 6080
HEALTHCHECK --interval=10s --timeout=5s --start-period=45s --retries=3 CMD ["/usr/bin/python3", "/opt/pointdrop/container/health.py"]
ENTRYPOINT ["dbus-run-session", "--", "bash", "/opt/pointdrop/container/start.sh"]
