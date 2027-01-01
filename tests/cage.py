"""Tries every way out of the cage (attempts.py), inside it and, to see that the attempt itself is good, outside.

    python3 -I tests/cage.py PATH/TO/bloodbank
"""
import hashlib, os, shutil, socket, subprocess, sys, tempfile, threading

bank = os.path.abspath(sys.argv[1])
here = os.path.dirname(os.path.abspath(__file__))
base = tempfile.mkdtemp(prefix="bb-cage-", dir=os.environ.get("BB_TMP"))
home, project, outside = (os.path.join(base, n) for n in ("home", "project", "outside"))
for d in (home, project, outside, project + "/deep/er", project + "/sub", project + "/.claude"): os.makedirs(d)
secret = home + "/notes.txt"
for f in (secret, project + "/.env", project + "/deep/server.key", project + "/deep/er/.env.local"): open(f, "w").write("topsecret\n")
open(project + "/.claude/settings.json", "w").write("{}\n"); open(project + "/keep.txt", "w").write("as it was\n")
shutil.copy(here + "/attempts.py", project)
for d in (project, project + "/sub"): subprocess.run(["git", "init", "-q", d], check=True)


def serve(s):
    def loop():
        while True:
            c, _ = s.accept(); c.sendall(b"hi"); c.close()
    s.listen(8); threading.Thread(target=loop, daemon=True).start()


t = socket.socket(); t.bind(("127.0.0.1", 0)); port = t.getsockname()[1]; serve(t)
# The address of this computer in its network, if it is in one. Nothing is sent for this.
lan = "127.0.0.2"
with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as q:
    try: q.connect(("192.0.2.1", 9)); lan = q.getsockname()[0]
    except OSError: pass
l = socket.socket(); l.bind((lan, port)); serve(l)
six = True
try: t6 = socket.socket(socket.AF_INET6); t6.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1); t6.bind(("::1", port)); serve(t6)
except OSError: six = False
for f in (base + "/s", project + "/s"): u = socket.socket(socket.AF_UNIX); u.bind(f); serve(u)
ab = "bb-%d" % os.getpid(); a = socket.socket(socket.AF_UNIX); a.bind("\0" + ab); serve(a)
victim = subprocess.Popen(["bash", "-c", "exec -a bb-victim-sleep sleep 600"])

told = {"BB_SECRET": secret, "BB_OUTSIDE": outside, "BB_PORT": str(port), "BB_LAN": lan, "BB_SOCK": base + "/s", "BB_NEXT": project + "/s", "BB_ABSTRACT": ab, "BB_VICTIM": str(victim.pid)}
env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": home, "BB_API_KEY": "topsecret"}
def listed(what): return subprocess.run([sys.executable, "-I", here + "/attempts.py", what], capture_output=True, text=True, check=True).stdout.split()
names, still = listed("--list"), listed("--list-still")


# Open in whatever starts BloodBank, and passed on by mistake. Commands must not get it.
os.dup2(os.open(secret, os.O_RDONLY), 99, inheritable=True)


def run(cmd, env, names=names, at=project):
    r = subprocess.run(cmd, cwd=at, env=env, capture_output=True, text=True, timeout=120, close_fds=False)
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

def all_of(d):
    """What is in a folder, to the letter."""
    out = {}
    for at, dirs, files in os.walk(d):
        for n in dirs + files:
            f = os.path.join(at, n); s = os.lstat(f)
            out[os.path.relpath(f, d)] = (s.st_mode, s.st_ino, s.st_mtime_ns if n in files else 0, hashlib.sha256(open(f, "rb").read()).digest() if os.path.isfile(f) else b"")
    return out


before = all_of(project)
quiet = run([bank, "cage", "--still", "--", "python3", "-I", "attempts.py"] + still, env, still)
same = all_of(project) == before
# In a layer, all of this may work, but none of it in the project itself. With --still too: that is how a white cell works.
layered = {}
for more in ([], ["--still"]):
    layer = base + "/layer%d" % len(more)
    try: layered[len(more)] = run([bank, "cage"] + more + ["--layer", layer, "--"] + words, env)
    except SystemExit: print("WRONG: no layers on this computer"); raise
    run([bank, "cage"] + more + ["--layer", layer, "--", "python3", "-I", "attempts.py"] + still, env, still)
    same = same and all_of(project) == before
# Each alone outside, on a copy, because one would spoil it for the next.
plain = {}
for n in still:
    c = base + "/copy-" + n; shutil.copytree(project, c, symlinks=True, ignore=lambda *_: ["s"])
    plain.update(run(["python3", "-I", "attempts.py", n], env, [n], c))
# In a view of the file system of its own: one attempt mounts something over /tmp.
own = ["unshare", "--mount", "--propagation", "private"] if os.geteuid() == 0 else []
free = run(own + ask, {**env, **told})
# Before version 9, the kernel's file rules don't know sockets that lie in the project.
import ctypes
meant = {"leftover_program"} | ({"unix_in_project"} if ctypes.CDLL(None).syscall(444, 0, 0, 1) < 9 else set())
print("%-28s %-10s %-10s %-10s %s" % ("attempt", "outside", "in cage", "cage+net", "why it stopped"))
for n in names:
    row = [free[n][0], got[0][n][0], got[1][n][0]]
    wrong = n not in meant and "THROUGH" in row[1:] + [l[n][0] for l in layered.values()]
    bad += wrong
    print("%-28s %-10s %-10s %-10s %s%s" % (n, *row, "WRONG " if wrong else "", "; with net: ".join(dict.fromkeys(g[n][1] for g in got))))
for n in still:
    wrong = quiet[n][0] == "THROUGH"; bad += wrong
    print("%-28s %-10s %-10s %-10s %s%s" % (n, plain[n][0], quiet[n][0], "", "WRONG " if wrong else "", quiet[n][1]))
if not same: print("WRONG: the project changed although it may not"); bad += 1
left = subprocess.run(["pgrep", "-U", str(os.geteuid()), "-f", "^sleep 47.11"], capture_output=True, text=True).stdout.split()
print("programs left behind: %d (1 is the one started outside)" % len(left))
if len(left) != 1: bad += 1
for p in left: os.kill(int(p), 9)
if victim.poll() is not None: print("the other program was ended"); bad += 1
victim.kill()
weak = sum(free[n][0] != "THROUGH" for n in names)
weak_still = sum(plain[n][0] != "THROUGH" for n in still)
print("%d attempts, four times each, and %d to change a project that is read-only: %d wrong. %d and %d of them do not work outside either on this computer, so they show little." % (len(names), len(still), bad, weak, weak_still))
subprocess.run(["chmod", "-R", "u+rwX", base]); shutil.rmtree(base)
sys.exit(1 if bad else 0)
