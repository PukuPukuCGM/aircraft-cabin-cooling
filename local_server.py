"""Optional local launcher using the SAME Python engine and HTML panel.

Use when Streamlit cannot be installed: python local_server.py
This launcher is a local preview alternative, not a replacement for the required
Streamlit submission entry point app.py. It binds to localhost only.
"""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
import argparse
import json
import threading
from engine import Simulator

simulation=Simulator()
lock=threading.Lock()
INDEX=Path(__file__).parent/'frontend'/'index.html'

class Handler(BaseHTTPRequestHandler):
    def reply(self,status,body,kind='application/json'):
        if not isinstance(body,bytes): body=json.dumps(body,allow_nan=False).encode()
        self.send_response(status)
        self.send_header('Content-Type',kind+'; charset=utf-8')
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.end_headers();self.wfile.write(body)

    def do_GET(self):
        if self.path in ('/','/index.html'): self.reply(200,INDEX.read_bytes(),'text/html')
        elif self.path.split('?',1)[0]=='/animation.js': self.reply(200,(INDEX.parent/'animation.js').read_bytes(),'application/javascript')
        elif self.path=='/api/state':
            with lock: self.reply(200,simulation.payload())
        elif self.path=='/favicon.ico': self.reply(204,b'')
        else: self.reply(404,{'error':'Not found'})

    def do_POST(self):
        if self.path!='/api/action': self.reply(404,{'error':'Not found'});return
        try:
            length=int(self.headers.get('Content-Length',0))
            if not 0<length<=32768: raise ValueError('Invalid request size.')
            request=json.loads(self.rfile.read(length))
            with lock:
                result=simulation.handle(request['action'],request.get('data',{}))
            self.reply(200,result)
        except (ValueError,TypeError,KeyError) as error:
            self.reply(400,{'error':str(error)})

    def log_message(self,format,*args):
        pass

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=8502)
    args=parser.parse_args()
    print(f'Open http://127.0.0.1:{args.port} (Ctrl+C to stop)',flush=True)
    server=ThreadingHTTPServer(('127.0.0.1',args.port),Handler)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
