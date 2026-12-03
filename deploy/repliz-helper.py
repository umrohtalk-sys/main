#!/usr/bin/env python3
"""Penghubung Repliz untuk server. Pakai: repliz-helper.py repliz <tool> '<json>'
Kunci dari environment REPLIZ_USER dan REPLIZ_PASS (tidak pernah dari file di repo)."""
import sys, json, os, base64, urllib.request
if len(sys.argv) < 3 or sys.argv[1] != 'repliz': sys.exit('pakai: repliz-helper.py repliz <tool> [json]')
user, pw = os.environ.get('REPLIZ_USER'), os.environ.get('REPLIZ_PASS')
if not user or not pw: sys.exit('REPLIZ_USER/REPLIZ_PASS belum diatur')
name, args = sys.argv[2], (json.loads(sys.argv[3]) if len(sys.argv) > 3 else {})
url, auth = 'https://mcp.repliz.com/mcp', 'Basic ' + base64.b64encode(f'{user}:{pw}'.encode()).decode()
def call(method, params, i=1, sid=None):
    h = {'Authorization': auth, 'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream'}
    if sid: h['Mcp-Session-Id'] = sid
    r = urllib.request.urlopen(urllib.request.Request(url, json.dumps({'jsonrpc': '2.0', 'id': i, 'method': method, 'params': params}).encode(), h), timeout=60)
    sid = r.headers.get('Mcp-Session-Id') or sid; out = None
    for l in r.read().decode().splitlines():
        l = l[6:] if l.startswith('data: ') else l
        if l.strip().startswith('{'): out = json.loads(l)
    return out, sid
_, sid = call('initialize', {'protocolVersion': '2025-03-26', 'capabilities': {}, 'clientInfo': {'name': 'edugame', 'version': '1'}})
if sid:
    try: urllib.request.urlopen(urllib.request.Request(url, json.dumps({'jsonrpc': '2.0', 'method': 'notifications/initialized'}).encode(), {'Authorization': auth, 'Content-Type': 'application/json', 'Mcp-Session-Id': sid, 'Accept': 'application/json, text/event-stream'}), timeout=30)
    except Exception: pass
r, _ = call('tools/call', {'name': name, 'arguments': args}, 2, sid)
if 'error' in r: sys.exit('ERROR ' + json.dumps(r['error']))
for c in r['result'].get('content', []): print(c.get('text', ''))
