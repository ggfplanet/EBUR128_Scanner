import sys
import os
import tempfile
import traceback

def main_with_crash_handler():
    try:
        # Create dummy streams FIRST because --windowed mode on Windows has no console handles.
        # This prevents any subprocesses or print statements in external libraries from hanging the app.
        if sys.stdin is None:
            sys.stdin = open(os.devnull, "r")
        if sys.stdout is None:
            sys.stdout = open(os.devnull, "w")
        if sys.stderr is None:
            sys.stderr = open(os.devnull, "w")

        # Give our bundled directory priority in PATH so bundled ffmpeg is found implicitly
        if getattr(sys, 'frozen', False):
            base_dir = getattr(sys, '_MEIPASS', os.path.dirname(sys.executable))
            exe_dir = os.path.dirname(sys.executable)
            frameworks_dir = os.path.normpath(os.path.join(exe_dir, "..", "Frameworks"))
            os.environ["PATH"] = base_dir + os.pathsep + frameworks_dir + os.pathsep + exe_dir + os.pathsep + os.environ.get("PATH", "")
        else:
            proj_dir = os.path.dirname(os.path.abspath(__file__))
            os.environ["PATH"] = proj_dir + os.pathsep + os.environ.get("PATH", "")

        # Windows Smart App Control / Zone.Identifier Mark of the Web automatisch entfernen
        try:
            from core.binary_helper import unblock_bundled_binaries
            unblock_bundled_binaries()
        except Exception:
            pass

        from ui.app import run_app
        run_app()

    except Exception as e:
        # Write crash log to Desktop (if available) or Temp so the user can find it
        desktop_dir = os.path.join(os.path.expanduser("~"), "Desktop")
        log_dir = desktop_dir if os.path.isdir(desktop_dir) else tempfile.gettempdir()
        crash_log_path = os.path.join(log_dir, "EBUR128_Scanner_Crash_Log.txt")
        try:
            with open(crash_log_path, "w", encoding="utf-8") as f:
                f.write("A critical error occurred:\n\n")
                traceback.print_exc(file=f)
        except Exception:
            pass
        # Ensure process exits
        sys.exit(1)

if __name__ == "__main__":
    main_with_crash_handler()

