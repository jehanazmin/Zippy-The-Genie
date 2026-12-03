import socket
import sys
import threading
import time
import webbrowser

from twenty import settings

def free_port(preferred: int):
    for port in (preferred, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            try:
                probe.bind(("127.0.0.1", port))
            except OSError:
                continue
            return probe.getsockname()[1]
    raise RuntimeError("No free port on this computer.")

def quiet_output():
    if sys.stdout is None or sys.stderr is None:
        log = open(settings.data_dir() / "launcher.log", "a", encoding="utf-8")
        sys.stdout = sys.stdout or log
        sys.stderr = sys.stderr or log

def start_server(port: int):
    import uvicorn
    from twenty.api import app
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_config=None, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 60
    while not server.started and thread.is_alive() and time.monotonic() < deadline:
        time.sleep(0.1)
    if not server.started:
        raise RuntimeError("The game server did not start. See launcher.log in the game's data folder.")
    return server, thread

def stop(server, thread):
    server.should_exit = True
    thread.join(timeout=5)

def window(url: str, server, thread):
    import tkinter as tk
    root = tk.Tk()
    root.title("Twenty Questions")
    root.geometry("380x190")
    root.resizable(False, False)
    tk.Label(root, text="Twenty Questions is running", font=("TkDefaultFont", 13, "bold")).pack(pady=(18, 4))
    tk.Label(root, text=url, fg="#5b3df5").pack()
    tk.Label(root, text="Close this window to stop the game.", fg="#555").pack(pady=(4, 10))
    buttons = tk.Frame(root)
    buttons.pack()

    def close():
        stop(server, thread)
        root.destroy()

    tk.Button(buttons, text="Open the game", width=14, command=lambda: webbrowser.open(url)).pack(side="left", padx=6)
    tk.Button(buttons, text="Stop the game", width=14, command=close).pack(side="left", padx=6)
    root.protocol("WM_DELETE_WINDOW", close)
    root.mainloop()

def console(url: str, server, thread):
    print(f"Twenty Questions is running at {url}")
    print("Close this window or press Ctrl+C to stop the game.")
    try:
        while thread.is_alive():
            time.sleep(0.5)
    except KeyboardInterrupt:
        stop(server, thread)

def main():
    quiet_output()
    port = free_port(int(settings.optional("API_PORT", "8401")))
    server, thread = start_server(port)
    url = f"http://127.0.0.1:{port}/"
    webbrowser.open(url)
    try:
        window(url, server, thread)
    except Exception:
        console(url, server, thread)

if __name__ == "__main__":
    main()
