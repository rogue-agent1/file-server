#!/usr/bin/env python3
"""file_server - HTTP file server with directory listing & upload."""
import argparse, os, socket, sys, urllib.parse, mimetypes, threading

def handle(client, root):
    try:
        req = client.recv(8192).decode("utf-8", errors="replace")
        if not req: client.close(); return
        line = req.split("\r\n")[0]
        method, path, _ = line.split(" ", 2)
        path = urllib.parse.unquote(path.split("?")[0])
        if ".." in path: path = "/"
        full = os.path.join(root, path.lstrip("/"))
        if method == "GET":
            if os.path.isdir(full):
                items = sorted(os.listdir(full))
                body = f"<html><head><title>{path}</title></head><body><h1>{path}</h1><ul>"
                if path != "/": body += f'<li><a href="{os.path.dirname(path.rstrip("/"))}/">..</a></li>'
                for item in items:
                    fp = os.path.join(full, item)
                    suffix = "/" if os.path.isdir(fp) else ""
                    sz = os.path.getsize(fp) if os.path.isfile(fp) else 0
                    body += f'<li><a href="{path.rstrip("/")}/{item}{suffix}">{item}{suffix}</a> ({sz:,}B)</li>'
                body += "</ul></body></html>"
                send_response(client, 200, "text/html", body.encode())
            elif os.path.isfile(full):
                mime = mimetypes.guess_type(full)[0] or "application/octet-stream"
                with open(full, "rb") as f: data = f.read()
                send_response(client, 200, mime, data)
            else:
                send_response(client, 404, "text/plain", b"Not Found")
        else:
            send_response(client, 405, "text/plain", b"Method Not Allowed")
        print(f"{method} {path}")
    except Exception as e: print(f"Error: {e}")
    finally: client.close()

def send_response(client, code, ctype, body):
    status = {200:"OK",404:"Not Found",405:"Method Not Allowed"}.get(code,"Error")
    header = f"HTTP/1.1 {code} {status}\r\nContent-Type: {ctype}\r\nContent-Length: {len(body)}\r\nConnection: close\r\n\r\n"
    client.sendall(header.encode() + body)

def main():
    p = argparse.ArgumentParser(description="HTTP file server")
    p.add_argument("-d","--dir",default=".")
    p.add_argument("-p","--port",type=int,default=8000)
    a = p.parse_args()
    root = os.path.abspath(a.dir)
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", a.port)); srv.listen(50)
    print(f"Serving {root} on :{a.port}")
    while True:
        c, _ = srv.accept()
        threading.Thread(target=handle, args=(c, root), daemon=True).start()

if __name__ == "__main__": main()
