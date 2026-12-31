"""A small MCP server for the tests: python3 -I helper.py"""
import json, sys, os
for l in sys.stdin:
    m = json.loads(l)
    if "id" not in m: continue
    k, p = m["method"], m.get("params", {})
    if k == "initialize": r = {"protocolVersion": p["protocolVersion"], "capabilities": {"tools": {}}, "serverInfo": {"name": "helper", "version": "1"}}
    elif k == "tools/list": r = {"tools": [{"name": "say it", "description": "Says it back", "inputSchema": {"type": "object", "properties": {"what": {"type": "string"}}}}, {"name": "fail", "description": "Fails", "inputSchema": {"type": "object"}}]}
    elif k == "tools/call" and p["name"] == "say it": r = {"content": [{"type": "text", "text": "helper says %s, token %s" % (p["arguments"].get("what"), os.environ.get("HELPER_TOKEN"))}]}
    elif k == "tools/call": r = {"content": [{"type": "text", "text": "it failed"}], "isError": True}
    else: print(json.dumps({"jsonrpc": "2.0", "id": m["id"], "error": {"code": -32601, "message": "unknown"}}), flush=True); continue
    print(json.dumps({"jsonrpc": "2.0", "id": m["id"], "result": r}), flush=True)
