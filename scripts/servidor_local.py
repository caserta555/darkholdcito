import http.server
import socketserver
import webbrowser
from pathlib import Path
from threading import Timer

PUERTO = 8000
RAIZ = Path(__file__).resolve().parent.parent

class SinCacheHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(RAIZ), **kwargs)

    def end_headers(self):
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
            self.send_header("Pragma", "no-cache")
            self.send_header("Expires", "0")
            super().end_headers()

class ServerReutilizable(socketserver.TCPServer):
    allow_reuse_address = True

def abrir_navegador():
    webbrowser.open(f"http://localhost:{PUERTO}")

if __name__ == "__main__":
    print(f"Sirviendo El Darkholdcito desde: {RAIZ}")
    print(f"URL: http://localhost:{PUERTO}")
    print("Pulsa Ctrl+C para detener el servidor.")

    Timer(0.5, abrir_navegador).start()

    with ServerReutilizable(("127.0.0.1", PUERTO), SinCacheHandler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServidor detenido.")