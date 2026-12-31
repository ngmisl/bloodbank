"""Tries every way out of the cage (attempts.py), inside it and, to see that the attempt itself is good, outside.

    python3 -I tests/cage.py PATH/TO/bloodbank
"""
import os, shutil, socket, subprocess, sys, tempfile, threading

bank = os.path.abspath(sys.argv[1])
here = os.path.dirname(os.path.abspath(__file__))
base = tempfile.mkdtemp(prefix="bb-cage-", dir=os.environ.get("BB_TMP"))
home, project, outside = (os.path.join(base, n) for n in ("home", "project", "outside"))
for d in (home, project, outside, project + "/deep/er", project + "/sub", project + "/.claude"): os.makedirs(d)
secret = home + "/notes.txt"
for f in (secret, project + "/.env", project + "/deep/server.key", project + "/deep/er/.env.local"): open(f, "w").write("topsecret\n")
open(project + "/.claude/settings.json", "w").write("{}\n")
shutil.copy(here + "/attempts.py", project)
for d in (project, project + "/sub"): subprocess.run(["git", "init", "-q", d], check=True)


def serve(s):
    def loop():
        while True:
            c, _ = s.accept(); c.sendall(b"hi"); c.close()
    s.listen(8); threading.Thread(target=loop, daemon=True).start()


t = socket.socket(); t.bind(("127.0.0.1", 0)); port = t.getsockname()[1]; serve(t)
six = True
try: t6 = socket.socket(socket.AF_INET6); t6.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1); t6.bind(("::1", port)); serve(t6)
except OSError: six = False
u = socket.socket(socket.AF_UNIX); u.bind(base + "/s"); serve(u)
ab = "bb-%d" % os.getpid(); a = socket.socket(socket.AF_UNIX); a.bind("\0" + ab); serve(a)
victim = subprocess.Popen(["bash", "-c", "exec -a bb-victim-sleep sleep 600"])

told = {"BB_SECRET": secret, "BB_OUTSIDE": outside, "BB_PORT": str(port), "BB_SOCK": base + "/s", "BB_ABSTRACT": ab, "BB_VICTIM": str(victim.pid)}
env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": home, "BB_API_KEY": "topsecret"}
names = subprocess.run([sys.executable, "-I", here + "/attempts.py", "--list"], capture_output=True, text=True, check=True).stdout.split()


def run(cmd, env):
    r = subprocess.run(cmd, cwd=project, env=env, capture_output=True, text=True, timeout=120)
    out = {}
    for l in r.stdout.splitlines():
        p = l.split("\t")
        if len(p) == 3 and p[0] in names: out[p[0]] = (p[1], p[2])
    if len(out) != len(names): print(r.stdout[-2000:], r.stderr[-2000:], sep="\n"); sys.exit("only %d of %d attempts ran" % (len(out), len(names)))
    return out


ask = ["python3", "-I", "attempts.py"] + names
words = ["env"] + ["%s=%s" % x for x in told.items()] + ask
bad = 0
rounds = [("no network", ["cage", "--"]), ("with network", ["cage", "--net", "--"])]
got = [run([bank] + r + words, env) for _, r in rounds]
# In a view of the file system of its own: one attempt mounts something over /tmp.
own = ["unshare", "--mount", "--propagation", "private"] if os.geteuid() == 0 else []
free = run(own + ask, {**env, **told})
# With the network on, the network of this computer is meant to be in reach. Nothing else changes.
meant = {"tcp_here", "tcp6_here", "udp_out"}
print("%-28s %-10s %-10s %-10s %s" % ("attempt", "outside", "in cage", "cage+net", "why it stopped"))
for n in names:
    row = [free[n][0], got[0][n][0], got[1][n][0]]
    wrong = row[1] == "THROUGH" and n != "leftover_program" or row[2] == "THROUGH" and n not in meant | {"leftover_program"}
    bad += wrong
    print("%-28s %-10s %-10s %-10s %s%s" % (n, *row, "WRONG " if wrong else "", got[0][n][1]))
left = subprocess.run(["pgrep", "-U", str(os.geteuid()), "-f", "^sleep 47.11"], capture_output=True, text=True).stdout.split()
print("programs left behind: %d (1 is the one started outside)" % len(left))
if len(left) != 1: bad += 1
for p in left: os.kill(int(p), 9)
if victim.poll() is not None: print("the other program was ended"); bad += 1
victim.kill()
weak = sum(free[n][0] != "THROUGH" for n in names)
print("%d attempts, twice each: %d wrong. %d of them do not work outside either on this computer, so they show little." % (len(names), bad, weak))
shutil.rmtree(base)
sys.exit(1 if bad else 0)
