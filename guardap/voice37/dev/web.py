import http.server, json, os
S="/home/claude/new36/vsim"
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(s):
        D=open(S+"/cur").read().strip(); c=200
        if s.path=="/wk/s": b=open(D+"/mini.html","rb").read()
        elif s.path=="/wk/api/s/me": b=b'{"groups":[]}'
        elif s.path.startswith("/wk/gs/voice/"): f=D+"/wkgames/voice/"+s.path.split("/")[-1]; ok=os.path.isfile(f); c=200 if ok else 404; b=open(f,"rb").read() if ok else b""
        else: ok=os.path.isfile(D+"/wvoice.py"); c=200 if ok else 404; b=json.dumps({"ok":True,"list":[],"mine":""}).encode()
        s.send_response(c); s.end_headers(); s.wfile.write(b)
    def log_message(s,*a): pass
http.server.ThreadingHTTPServer(("127.0.0.1",10083),H).serve_forever()
