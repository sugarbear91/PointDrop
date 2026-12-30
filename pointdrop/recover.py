"""Restore a Point Drop user's cursor theme without opening GTK."""
from .security import protect_runtime
from .core import Library,apply,refresh_system_cursors,cleanup_generated_themes,xfce_get
from .reactive import ReactiveProject,ReactiveController
from .profile import ProfileLock

def main():
    protect_runtime()
    with ProfileLock():
        lib=Library()
        ReactiveController(ReactiveProject(lib.path)).stop()
        theme=apply(lib,set())
        warning=refresh_system_cursors(theme)
        count=cleanup_generated_themes(theme) if xfce_get()==theme else 0
        print(f"XFCE cursor theme: {theme}")
        print(f"Removed {count} unused Point Drop themes. Saved cursor collection retained.")
        print(warning or "Named cursor refresh requested. Reopen any apps that still display a custom cursor.")

if __name__=="__main__":
    try:main()
    except Exception as exc:
        import sys
        print(f"Could not complete restoration: {exc}",file=sys.stderr)
        sys.exit(1)
