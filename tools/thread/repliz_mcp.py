"""Klien MCP Repliz di dalam repo, tanpa kunci di file.

Kunci dibaca dari environment (GitHub Actions secret / Network secrets):
  REPLIZ_ACCESS_KEY, REPLIZ_SECRET_KEY   -> header Basic auth
  REPLIZ_MCP_URL (opsional, default https://mcp.repliz.com/mcp)

Pakai dari kode:  from repliz_mcp import panggil; panggil("repliz_list_schedules", {...})
Pakai dari shell: python3 tools/thread/repliz_mcp.py repliz_list_accounts '{}'
"""
import base64, json, os, sys, urllib.request

URL = os.environ.get("REPLIZ_MCP_URL", "https://mcp.repliz.com/mcp")


def tersedia():
    return bool(os.environ.get("REPLIZ_ACCESS_KEY") and os.environ.get("REPLIZ_SECRET_KEY"))


def _auth():
    pasangan = f"{os.environ['REPLIZ_ACCESS_KEY']}:{os.environ['REPLIZ_SECRET_KEY']}".encode()
    return "Basic " + base64.b64encode(pasangan).decode()


def _kirim(body, sid=None, timeout=120):
    h = {"Authorization": _auth(), "Content-Type": "application/json",
         "Accept": "application/json, text/event-stream"}
    if sid: h["Mcp-Session-Id"] = sid
    r = urllib.request.urlopen(urllib.request.Request(URL, json.dumps(body).encode(), h), timeout=timeout)
    sid = r.headers.get("Mcp-Session-Id") or sid
    out = None
    for baris in r.read().decode().splitlines():
        baris = baris[6:] if baris.startswith("data: ") else baris
        if baris.strip().startswith("{"): out = json.loads(baris)
    return out, sid


def panggil_teks(tool, args):
    """Kembalikan teks mentah hasil tool (sama seperti keluaran helper mcp.py)."""
    _, sid = _kirim({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                     "params": {"protocolVersion": "2025-03-26", "capabilities": {},
                                "clientInfo": {"name": "repo-cek-thread", "version": "1"}}})
    if sid:
        try: _kirim({"jsonrpc": "2.0", "method": "notifications/initialized"}, sid, timeout=30)
        except Exception: pass
    r, _ = _kirim({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                   "params": {"name": tool, "arguments": args}}, sid)
    if "error" in r: return f"ERROR {r['error']}"
    return "\n".join(c.get("text", "") for c in r["result"].get("content", []))


if __name__ == "__main__":
    print(panggil_teks(sys.argv[1], json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}))
