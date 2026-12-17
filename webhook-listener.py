import hashlib
import hmac
import json
import os
import signal
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

WEBHOOK_SECRET = os.getenv('WEBHOOK_SECRET', '').encode()
BUILD_SCRIPT = os.getenv('BUILD_SCRIPT')
MAX_BODY = 1024 * 1024


class Handler(BaseHTTPRequestHandler):
    timeout = 10
    server_version = 'webhook'
    sys_version = ''

    def reply(self, code, text):
        body = text.encode()
        self.send_response(code)
        self.send_header('Content-Type', 'text/plain; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != '/':
            return self.reply(404, 'Not found')

        try:
            length = int(self.headers.get('Content-Length') or 0)
        except ValueError:
            return self.reply(400, 'Invalid Content-Length')
        if length < 0 or length > MAX_BODY:
            return self.reply(413, 'Payload too large')
        raw = self.rfile.read(length)

        signature = self.headers.get('X-Hub-Signature-256', '')
        if WEBHOOK_SECRET:
            if not signature:
                return self.reply(401, 'Missing signature')
            mac = hmac.new(WEBHOOK_SECRET, raw, hashlib.sha256)
            if not hmac.compare_digest(f'sha256={mac.hexdigest()}', signature):
                return self.reply(403, 'Invalid signature')

        try:
            data = json.loads(raw)
        except ValueError:
            data = None
        if not data or not isinstance(data, dict):
            return self.reply(400, 'Invalid JSON payload')

        if data.get('ref') == 'refs/heads/main':
            try:
                subprocess.Popen([BUILD_SCRIPT])
            except Exception as e:
                return self.reply(500, f'Failed to trigger build: {e}')
            return self.reply(200, 'Build triggered')

        return self.reply(200, 'Ignored - not main branch')


if __name__ == '__main__':
    signal.signal(signal.SIGCHLD, signal.SIG_IGN)
    ThreadingHTTPServer(('0.0.0.0', 8080), Handler).serve_forever()
