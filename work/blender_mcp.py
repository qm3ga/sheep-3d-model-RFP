import json
from pathlib import Path
import socket
import sys

code = Path(sys.argv[1]).read_text() if len(sys.argv) > 1 else sys.stdin.read()
encoder = json.JSONDecoder()
with socket.create_connection(('127.0.0.1', 9876), timeout=10) as client:
    client.settimeout(1800)
    client.sendall(json.dumps({'type': 'execute_code', 'params': {'code': code}}).encode())
    payload = bytearray()
    while chunk := client.recv(65536):
        payload.extend(chunk)
        try:
            reply, _ = encoder.raw_decode(payload.decode())
            break
        except (json.JSONDecodeError, UnicodeDecodeError):
            continue
    else:
        raise RuntimeError(f'Blender returned an incomplete response: {payload!r}')
if reply['status'] != 'success' or not reply['result'].get('executed', False):
    raise RuntimeError(reply)
print(reply['result']['result'], end='')
