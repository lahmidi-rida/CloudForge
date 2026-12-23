"""Bounded synthetic work, per-process instrumentation and a read-only dashboard."""
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import math
import os
import socket
import threading
import time

ROOT = Path(__file__).resolve().parent


class Stats:
    def __init__(self):
        self.guard = threading.Lock()
        self.latencies = deque(maxlen=1000)
        self.total = self.active = 0
        self.start = time.monotonic()

    def record(self,elapsed):
        with self.guard:
            self.latencies.append(elapsed)
            self.total += 1
            self.active -= 1

    def snapshot(self):
        with self.guard:
            samples = sorted(self.latencies)
            return dict(node=socket.gethostname(),total=self.total,active=self.active,
                        uptime=round(time.monotonic()-self.start,1),
                        p95=round(samples[math.ceil(.95*len(samples))-1],3) if samples else None)


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def do_GET(self):
        mime = "application/json"
        stats = self.server.stats
        if self.path=="/":
            data = (ROOT/"index.html").read_bytes()
            mime = "text/html; charset=utf-8"
        elif self.path=="/health":
            data = b'{"ready":true}'
        elif self.path=="/metrics":
            data = json.dumps(stats.snapshot()).encode()
        elif self.path=="/work":
            start = time.perf_counter()
            with stats.guard:
                stats.active += 1
            try:
                value = sum(i*i%997 for i in range(5000))
                data = json.dumps({"result":value}).encode()
            finally:
                stats.record(1000*(time.perf_counter()-start))
            if os.getenv("CF_LOG")=="1":
                print(json.dumps(stats.snapshot()),flush=True)
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type",mime)
        self.send_header("Content-Length",str(len(data)))
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        self.wfile.write(data)


def create(host="127.0.0.1",port=8800):
    server = ThreadingHTTPServer((host,port),Handler)
    server.stats = Stats()
    return server


if __name__=="__main__":
    with create(os.getenv("CF_BIND","127.0.0.1")) as server:
        print("Open http://127.0.0.1:8800",flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
