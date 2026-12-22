"""Local development server and single-process WSGI application."""
import argparse
import json
import secrets
import time
from collections import OrderedDict
from math import isfinite
from pathlib import Path
from threading import Lock
from wsgiref.simple_server import make_server, WSGIRequestHandler

from game import Game

PAGE = Path(__file__).with_name('play.html').read_bytes()
sessions = OrderedDict()
lock = Lock()


def update(data):
    token = data.get('session')
    events = data.get('events', [])
    if not isinstance(events, list) or len(events) > 128:
        raise ValueError
    for event in events:
        if not isinstance(event, list) or not event or not isinstance(event[0], str):
            raise ValueError
        name, *args = event
        if name == 'keys':
            if not all(isinstance(key, str) for key in args):
                raise ValueError
        elif len(args) != {'down': 4, 'drag': 2}.get(name, 0) or not all(
                isinstance(v, (float, int)) and isfinite(v) and abs(v) < 10000 for v in args):
            raise ValueError
    with lock:
        now = time.monotonic()
        while sessions and next(iter(sessions.values()))[0] < now - 1800:
            sessions.popitem(last=False)
        if token is None:
            token = secrets.token_hex(16)
            game = Game()
        else:
            previous, game = sessions.pop(token)
            game.advance(now - previous)
        for event in events:
            game.command(*event)
        sessions[token] = now, game
        if len(sessions) > 128:
            sessions.popitem(last=False)
        return json.dumps(dict(session=token, **game.view())).encode()


def application(env, respond):
    method, path = env['REQUEST_METHOD'], env['PATH_INFO']
    status, mime, body = '200 OK', 'application/json', b'{}'
    if (method, path) == ('GET', '/'):
        mime, body = 'text/html; charset=utf-8', PAGE
    elif (method, path) == ('POST', '/frame'):
        try:
            size = int(env.get('CONTENT_LENGTH') or 0)
            if not 0 < size <= 16384 or env.get('CONTENT_TYPE') != 'application/json':
                raise ValueError
            data = json.loads(env['wsgi.input'].read(size))
            if not isinstance(data, dict):
                raise ValueError
            body = update(data)
        except KeyError:
            status = '410 Gone'
        except (ValueError, TypeError, OverflowError, RecursionError):
            status = '400 Bad Request'
    else:
        status = '404 Not Found'
    respond(status, [('Content-Type', mime), ('Cache-Control', 'no-store')])
    return [body]


class QuietHandler(WSGIRequestHandler):
    def log_request(self, code='-', size='-'):
        if str(code) != '200':
            super().log_request(code, size)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=8765)
    args = parser.parse_args()
    with make_server(args.host, args.port, application, handler_class=QuietHandler) as http:
        print(f'Playing at http://{args.host}:{http.server_port}/', flush=True)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass
