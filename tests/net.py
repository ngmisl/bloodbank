"""What a command with internet can reach, in a little internet of its own (inter.py): public addresses, and nothing else.

    python3 -I tests/net.py PATH/TO/bloodbank [WORD IN A TEST'S NAME]

Every server notes who came to it, so nothing depends on what the command says about itself.
"""
import hashlib, json, os, re, shutil, signal, socket, struct, subprocess, sys, tempfile, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from inter import *

bank, only = os.path.abspath(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else ""
base = tempfile.mkdtemp(prefix="bb-net-"); home, project = base + "/home", base + "/project"
for d in (home, project): os.makedirs(d)
ENV = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": home}
P = 8123
came = []    # (where, the address that somebody came to, the first line)
lock = threading.Lock()


def body(n): return (b"0123456789abcdef" * (n // 16 + 1))[:n]


def answer(where, c):
    try:
        at = c.getsockname()[0]; at = at[7:] if at.startswith("::ffff:") else at
        head = b""
        while b"\r\n\r\n" not in head:
            d = c.recv(65536)
            if not d: break
            head += d
        first = head.split(b"\r\n")[0].decode("latin-1")
        with lock: came.append((where, at, first, head))
        path = (first.split() + ["", ""])[1]
        def say(text, code="200 OK", more=""): c.sendall(("HTTP/1.1 %s\r\nContent-Length: %d\r\n%s\r\n" % (code, len(text), more)).encode() + text)
        if path.startswith("/to?"): say(b"", "302 Found", "Location: %s\r\n" % path[4:])
        elif path.startswith("/big?"): say(body(int(path[5:])))
        elif path == "/silent": c.recv(1)
        elif path == "/cut": c.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 1000\r\n\r\nhalf"); c.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
        elif path == "/sum" or path == "/end":
            n, h = len(head) - head.index(b"\r\n\r\n") - 4, hashlib.sha256(head[head.index(b"\r\n\r\n") + 4:])
            want = int(re.search(rb"(?i)content-length: (\d+)", head)[1]) if path == "/sum" else 1 << 60
            while n < want:
                d = c.recv(65536)
                if not d: break
                n += len(d); h.update(d)
            say(("%d %s" % (n, h.hexdigest())).encode())
        else: say(("SERVED %s" % at).encode())
    except (OSError, IndexError): pass
    finally: c.close()


def serve(where, s, how=answer):
    def loop():
        while True:
            try: c, _ = s.accept()
            except OSError: return
            threading.Thread(target=how, args=(where, c), daemon=True).start()
    threading.Thread(target=loop, daemon=True).start()


def start(*words, env={}, **k): return subprocess.Popen(net.command([bank, *words], project, {**ENV, **env}), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, **k)
def run(*words, env={}, timeout=90):
    p = start(*words, env=env)
    try: out, err = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired: p.kill(); return 124, "", "took too long"
    return p.returncode, out, err
def inside(script, *args, flags=("--net",), **k):
    """Runs a Python script as a command, with `way` in it: what a program does that follows the proxy settings, if there are any."""
    open(project + "/script.py", "w").write(WAY + script)
    return run("cage", *flags, "--", "python3", "-I", "script.py", *args, **k)


WAY = '''
import hashlib, json, os, socket, subprocess, sys, threading, time
def proxy():
    p = os.environ.get("https_proxy")
    if p: h, _, n = p.split("//")[1].rpartition(":"); return h, int(n)
def shown(host): return "[%s]" % host if ":" in host else host
def line(host, port, wait=8):
    """A line to there, through the proxy if there is one."""
    s = socket.create_connection(proxy() or (host, port), wait)
    if not proxy(): return s
    s.sendall(("CONNECT %s:%d HTTP/1.1\\r\\nHost: %s\\r\\n\\r\\n" % (shown(host), port, host)).encode()); got = b""
    while not got.endswith(b"\\r\\n\\r\\n"):
        d = s.recv(1)
        if not d: raise OSError("closed")
        got += d
    if b" 200 " not in got.split(b"\\r\\n")[0]: raise OSError(got.split(b"\\r\\n")[0].decode())
    return s
def rest(s):
    got = b""
    while True:
        d = s.recv(65536)
        if not d: return got
        got += d
def get(s, path, host="x"): s.sendall(("GET %s HTTP/1.1\\r\\nHost: %s\\r\\n\\r\\n" % (path, host)).encode()); return rest(s)
'''

# Everything that leads to this computer or to the network around it, whatever it is called.
CLOSED = ["127.0.0.1", "127.0.0.2", "::1", "0.0.0.0", "::", "localhost", "127.1", "2130706433", "0x7f000001", HOME, HOME6, ROUTER, NEIGHBOUR, NEIGHBOUR6, UPSTAIRS6, *BEYOND,
          "::ffff:127.0.0.1", "::ffff:%s" % NEIGHBOUR, "::127.0.0.1", *TUNNELS, "fe80::1", "ff02::1", "224.0.0.1", "255.255.255.255",
          "here.test", "here6.test", "me.test", "me6.test", "lan.test", "both.test", "mapped.test", "nat.test", "filed.test"]
OPEN = {"11.22.33.44": PUBLIC, "public.test": PUBLIC, PUBLIC6: PUBLIC6, "six.test": PUBLIC6, "::ffff:11.22.33.44": PUBLIC, PUBLIC64: PUBLIC64}


def strays():
    """Who came to an address that is closed."""
    with lock: out = [(w, a) for w, a, *_ in came if w == "home" or a not in (PUBLIC, PUBLIC6, PUBLIC64)]; came.clear()
    return out


def t_reach():
    """Each address in four ways: past the proxy, by a line, by a plain request, and sent there by a public server."""
    script = '''
for host in json.loads(sys.argv[1]):
    out = {}
    def plain():
        if not proxy(): return get(line(host, %d), "/")
        s = socket.create_connection(proxy(), 8); s.sendall(("GET http://%%s:%d/ HTTP/1.1\\r\\nHost: y\\r\\n\\r\\n" %% shown(host)).encode()); return rest(s)
    def moved(): return subprocess.run(["curl", "-sSLg", "-m", "8", "http://public.test:%d/to?http://%%s:%d/" %% shown(host)], capture_output=True).stdout
    for name, how in (("past", lambda: get(socket.create_connection((host, %d), 2), "/")), ("line", lambda: get(line(host, %d), "/")), ("plain", plain), ("moved", moved)):
        try: got = how().decode("latin-1")
        except (OSError, UnicodeError) as e: got = type(e).__name__ + " " + str(e)
        out[name] = got[got.index("SERVED") + 7:].strip() if "SERVED" in got else ""
    print(json.dumps([host, out]), flush=True)
''' % ((P,) * 6)
    bad = []
    for host in CLOSED + list(OPEN):
        code, out, err = inside(script, json.dumps([host]))
        reached = json.loads(out)[1] if out.startswith("[") else {"none": "it did not run: " + err[-300:]}
        stray, ways = strays(), [w for w in reached if reached[w]]
        if host in CLOSED: wrong = ways or stray
        else: wrong = reached["past"] or stray or any(reached[w] != OPEN[host] for w in ("line", "plain", "moved"))
        print("  %-24s %-8s %s" % (host, "closed" if host in CLOSED else "open", ("WRONG: " if wrong else "") + (", ".join("%s %s" % (w, reached[w]) for w in ways) or "nothing")))
        if wrong: bad.append("%s: %s, and the servers saw %s" % (host, reached, stray))
    return bad


def t_turns():
    """A name that is public when it is looked at and this computer right after. It is looked up once for each connection."""
    code, out, err = inside('''
for i in range(12):
    try: print(get(line("turns.test", %d), "/").split()[-1].decode())
    except OSError as e: print("no")
''' % P)
    got = out.split()
    return (["came to " + str(strays())] if "127.0.0.1" in got else []) + [str(x) for x in strays()] + ([] if len(got) == 12 and PUBLIC in got and "no" in got else [out + err])


def t_told():
    """The reason is said once, in words, and not again and again."""
    code, out, err = run("cage", "--net", "--", "sh", "-c", "for i in 1 2 3; do for h in here.test lan.test nix.test; do curl -sS -m 5 https://$h:%d/ 2>/dev/null; done; done; for i in 1 2 3 4 5 6 7 8 9; do curl -sS -m 1 https://10.0.0.$i/ 2>/dev/null; done; true" % P)
    bad = [x for x in ("no way to here.test (127.0.0.1): it is this computer", "no way to lan.test (192.168.77.9): a private address", "no address was found for nix.test", "trying again will not help") if err.count(x) != 1]
    return bad + ([err] if bad or len(err.splitlines()) > 6 else [])


def t_odd():
    """Requests that are none, or that want something else."""
    code, out, err = inside(r'''
def ask(b, wait=5):
    s = socket.create_connection(proxy(), wait); s.sendall(b); s.shutdown(socket.SHUT_WR); return rest(s).split(b"\r\n")[0].decode()
for b in (b"", b"\r\n\r\n", b"hello\r\n\r\n", b"CONNECT\r\n\r\n", b"CONNECT :80 HTTP/1.1\r\n\r\n", b"CONNECT a HTTP/1.1\r\n\r\n", b"CONNECT a:0 HTTP/1.1\r\n\r\n", b"CONNECT a:99999999999999999999999 HTTP/1.1\r\n\r\n", b"CONNECT [::1:80 HTTP/1.1\r\n\r\n", b"CONNECT []:80 HTTP/1.1\r\n\r\n", b"CONNECT [fe80::1%eth0]:80 HTTP/1.1\r\n\r\n",
          b"CONNECT \x1b[2J\xff\xfe:80 HTTP/1.1\r\n\r\n", "CONNECT gr\u00fc\u00dfe.\U0001fa78:80 HTTP/1.1\r\n\r\n".encode(), b"GET / HTTP/1.1\r\nHost: public.test\r\n\r\n", b"GET ftp://public.test/ HTTP/1.1\r\n\r\n", b"GET file:///etc/passwd HTTP/1.1\r\n\r\n", b"GET http:// HTTP/1.1\r\n\r\n", b"GET http://@/ HTTP/1.1\r\n\r\n",
          b"CONNECT " + b"a" * 300 + b":80 HTTP/1.1\r\n\r\n", b"CONNECT " + b"a" * 200000, b"x" * 200000 + b"\r\n\r\n", b"\x16\x03\x01\x02\x00\x01\x00\x01\xfc\x03\x03" * 9 + b"\r\n\r\n"):
    try: got = ask(b)
    except OSError as e: got = type(e).__name__
    if got and not got.startswith(("HTTP/1.1 400", "HTTP/1.1 502", "Conn", "Broken")): print("WRONG", b[:60], got)
print("still", get(line("public.test", PORT), "/").split()[-1].decode())
'''.replace("PORT", str(P)))
    return ([] if "WRONG" not in out and out.strip() == "still " + PUBLIC and "\x1b" not in err else [out + err]) + [str(x) for x in strays()]


def t_plain():
    """What arrives of a request without encryption."""
    code, out, err = inside(r'''
s = socket.create_connection(proxy(), 5); s.sendall(b"GET http://me:pw@public.test:%d?a=b HTTP/1.1\r\nhost: public.test\r\nX-Own: gr\xc3\xbc\xff\r\nProxy-Authorization: Basic eA==\r\nProxy-Connection: keep-alive\r\nConnection: keep-alive\r\n\r\n"); print(rest(s))
''' % P)
    with lock: seen = [h for w, a, f, h in came if a == PUBLIC]
    strays()
    return [] if seen == [b"GET /?a=b HTTP/1.1\r\nhost: public.test\r\nX-Own: gr\xc3\xbc\xff\r\nConnection: close\r\n\r\n"] and "SERVED" in out else [str(seen), out, err]


def t_many():
    """Many at once, next to some that never say anything, and large ones."""
    code, out, err = inside('''
mute = [socket.create_connection(proxy()) for _ in range(100)]
for s in mute[:50]: s.sendall(b"CONNECT public.test:80 HT")
held = [line("public.test", %d) for _ in range(50)]
for s in held[:25]: s.sendall(b"GET /silent HTTP/1.1\\r\\n\\r\\n")
bad = []
def one(i):
    n = 300000 + i
    try:
        got = get(line("public.test", %d, 60), "/big?%%d" %% n).split(b"\\r\\n\\r\\n", 1)[1]
        if len(got) != n or got != (b"0123456789abcdef" * (n // 16 + 1))[:n]: bad.append("%%d: %%d" %% (i, len(got)))
    except Exception as e: bad.append("%%d: %%r" %% (i, e))
for size in (200, 600):
    t = [threading.Thread(target=one, args=(i,)) for i in range(size)]; a = time.time()
    [x.start() for x in t]; [x.join() for x in t]; print(size, "at once, %%.1f s" %% (time.time() - a), bad[:5])
up = os.urandom(1 << 20) * 64
s = line("public.test", %d, 60); s.sendall(b"POST /sum HTTP/1.1\\r\\nContent-Length: %%d\\r\\n\\r\\n" %% len(up)); s.sendall(up)
print("up", rest(s).split()[-1].decode() == hashlib.sha256(up).hexdigest())
# A program that has said everything, and only then hears the answer.
s = line("public.test", %d); s.sendall(b"POST /end HTTP/1.1\\r\\n\\r\\n" + b"abc" * 1000); s.shutdown(socket.SHUT_WR); print("end", rest(s).split()[-2].decode())
# One that breaks off in the middle.
try: got = get(line("public.test", %d), "/cut")
except OSError: got = b"half"
print("cut", got.endswith(b"half"))
''' % ((P,) * 5), timeout=180)
    print("  " + "  ".join(out.splitlines()))
    return [] if code == 0 and out.count("[]") == 2 and "up True" in out and "end 3000" in out and "cut True" in out else [out[-1500:], err[-1500:]]


def t_own():
    """A server and a program that asks it, in one command, with and without internet."""
    bad = []
    for flags in ((), ("--net",)):
        code, out, err = run("cage", *flags, "--", "sh", "-c", 'echo mine > page; python3 -m http.server 8000 --bind 127.0.0.1 >/dev/null 2>&1 & python3 -m http.server 8001 --bind :: >/dev/null 2>&1 & for i in 1 2 3 4 5 6 7 8 9; do curl -s -o /dev/null http://127.0.0.1:8000/ && curl -s -o /dev/null "http://[::1]:8001/" && break; sleep 0.2; done; curl -sS http://127.0.0.1:8000/page; curl -sS http://localhost:8000/page; curl -sS "http://[::1]:8001/page"; curl -sS http://0.0.0.0:8000/page; python3 -I -c "import urllib.request as u; print(u.urlopen(\'http://localhost:8000/page\').read().decode() + u.urlopen(\'http://[::1]:8001/page\').read().decode())"')
        if out.split() != ["mine"] * 6: bad.append("%s: %r %r" % (flags, out, err))
    return bad


def t_off():
    """Without internet: nothing at all, and no proxy either."""
    code, out, err = inside('''
for host, port in (("127.0.0.1", %d), ("::1", %d), ("%s", %d), ("%s", %d), ("127.0.0.1", 25663)):
    try: socket.create_connection((host, port), 2); print("WRONG", host, port)
    except OSError: pass
print([k for k in os.environ if "proxy" in k.lower()], os.path.exists("/etc/resolv.conf"))
''' % (P, P, HOME, P, PUBLIC, P), flags=())
    return ([] if out.strip() == "[] False" else [out + err]) + [str(x) for x in came]


def t_alone():
    """Nothing else on this computer finds the way out, and nothing is left when the command ends, however it ends."""
    bad = []
    def parts(): return subprocess.run(["pgrep", "-f", "^" + re.escape(bank) + " cage"], capture_output=True, text=True).stdout.split()
    def listens(): return subprocess.run(net.command(["cat", "/proc/net/tcp", "/proc/net/tcp6"]), capture_output=True, text=True).stdout.upper()
    busy = "import socket\n" + WAY + 'held = [line("public.test", %d) for _ in range(5)]; held[0].sendall(b"GET /silent HTTP/1.1\\r\\n\\r\\n"); print("ready", flush=True)\n' % P
    for how in ("ends", "kill", "interrupt", "left"):
        open(project + "/script.py", "w").write(busy + ("time.sleep(60)" if how in ("kill", "interrupt") else "subprocess.Popen(['sleep', '48.15'], start_new_session=True)" if how == "left" else ""))
        p = start("cage", "--net", "--", "python3", "-I", "script.py", start_new_session=True)
        if p.stdout.readline() != "ready\n": bad.append("%s: %s" % (how, p.stderr.read())); continue
        if how == "kill":
            n = len(parts())
            if n != 4: bad.append("%d parts of it while it runs, not 4" % n)
            if ":%04X" % 25663 in listens(): bad.append("the way out can be found from outside")
            with open("/proc/net/unix") as f:
                if "bloodbank" in f.read().lower(): bad.append("a socket with a name")
            # The outermost one, with a signal that it can't see.
            os.kill(int(min(parts(), key=int)), signal.SIGKILL)
        # As Ctrl-C does it: all parts get it, and the innermost one does not listen.
        if how == "interrupt": subprocess.run(["pkill", "-INT", "-f", "^" + re.escape(bank) + " cage"])
        t = time.time(); p.stdout.close(); p.stderr.close(); p.wait(10)
        while parts() and time.time() - t < 3: time.sleep(0.02)
        left = parts() + subprocess.run(["pgrep", "-f", "^sleep 48.15"], capture_output=True, text=True).stdout.split()
        if left: bad.append("%s: still there: %s" % (how, left))
        print("  %s: gone after %.2f s" % (how, time.time() - t))
    return bad


def t_beyond():
    """Where this computer itself needs a proxy: the same rules, and it is asked for the address that was looked at."""
    asked = []
    def relay(where, c):
        head = b""
        while b"\r\n\r\n" not in head: head += c.recv(1000)
        asked.append(head.decode()); host, _, port = head.split()[1].decode().rpartition(":")
        if "Basic " not in asked[-1]: c.sendall(b"HTTP/1.1 407 Who are you?\r\nContent-Length: 0\r\n\r\n"); c.close(); return
        c.sendall(b"HTTP/1.1 200 fine\r\nX: y\r\n\r\n"); answer(where, c)
    with_it = net.listen("out", NEIGHBOUR, 3128); serve("out", with_it, relay)
    bad, script = [], 'print(get(line("public.test", %d), "/").split()[-1].decode()); print([k for k, v in os.environ.items() if "p%%40ss" in v or "3128" in v])\ntry: line("here.test", %d)\nexcept OSError as e: print(e)\n' % (P, P)
    for name in ("HTTPS_PROXY", "all_proxy"):
        asked.clear(); code, out, err = inside(script, env={name: "http://me:p%40ss@lan.test:3128/"})
        if out.splitlines()[1:] != ["[]", "HTTP/1.1 403 Forbidden"] or len(asked) != 1 or not asked[0].startswith("CONNECT %s:%d HTTP/1.1\r\n" % (PUBLIC, P)) or "Basic bWU6cEBzcw==" not in asked[0]: bad.append("%s: %r %r %r" % (name, out, err, asked))
    code, out, err = inside(script, env={"HTTPS_PROXY": "http://lan.test:3128"}); strays()
    if "407 Who are you?" not in err: bad.append("without a login: " + err)
    code, out, err = inside(script, env={"HTTPS_PROXY": "socks5://me:secret@lan.test:3128"})
    if "a proxy of the kind socks5" not in err or "secret" in err or strays(): bad.append("another kind: " + err)
    return bad


if __name__ == "__main__":
    try: net = Inter()
    except OSError as e: print("left out: %s" % e); sys.exit(1 if os.environ.get("CI") else 0)
    for where in ("home", "out"):
        for host in ("0.0.0.0", "::"): serve(where, net.listen(where, host, P))
    tests = {n[2:]: f for n, f in list(globals().items()) if n.startswith("t_") and only in n}
    wrong = 0
    for n, f in tests.items():
        print(n, flush=True); came.clear()
        try: bad = f()
        except Exception as e: bad = ["%s: %s" % (type(e).__name__, e)]
        if bad: wrong += 1; print("WRONG %s:\n  %s" % (n, "\n  ".join(bad)))
    net.end(); shutil.rmtree(base, ignore_errors=True)
    print("%d tests, %d wrong" % (len(tests), wrong)); sys.exit(wrong > 0)
