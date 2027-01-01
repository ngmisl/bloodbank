"""A little internet for the tests, so that none of them needs the real one: two networks in the kernel, joined by a cable.

`home` stands for the computer of a user. It has the address 192.168.77.2 and a public one of the newer kind, as at home.
`out` is everything beyond its cable: the router, a neighbour, and a few public servers. It also looks up names, see NAMES.

    net = Inter()                          None of it exists before this
    s = net.listen("out", "11.22.33.44", 80)     a socket there, for a server in this program
    net.command(["curl", ...], cwd, env)         how to start a program at home

Needs no root where the system lets ordinary users make namespaces. Where it does not (Ubuntu), it needs `sudo` without a
password, and then programs at home run as this user all the same.
"""
import ctypes, json, os, shutil, socket, struct, subprocess, sys, tempfile, threading, time

PUBLIC, PUBLIC6 = "11.22.33.44", "2a0b:33::44"
HOME, HOME6, ROUTER, NEIGHBOUR, NEIGHBOUR6, UPSTAIRS6 = "192.168.77.2", "2600:77:1::2", "192.168.77.1", "192.168.77.9", "2600:77:1::9", "2600:77:1:5::9"
# Behind the router, and not for everyone: another private network, and what clouds have for their machines.
BEYOND = ["10.9.9.9", "169.254.169.254", "168.63.129.16", "100.100.100.200"]
# An address of the older kind inside one of the newer kind. The first leads to a public one.
PUBLIC64, TUNNELS = "64:ff9b::b16:212c", ["64:ff9b::7f00:1", "64:ff9b::c0a8:4d09", "64:ff9b:1::7f00:1", "2002:7f00:1::1", "2001:0:7f00:1::1"]
NAMES = {
    "public.test": [PUBLIC], "six.test": [PUBLIC6], "here.test": ["127.0.0.1"], "here6.test": ["::1"], "me.test": [HOME], "me6.test": [HOME6], "lan.test": [NEIGHBOUR],
    "both.test": [PUBLIC, "127.0.0.1"], "mapped.test": ["::ffff:127.0.0.1"], "nat.test": ["64:ff9b::7f00:1"],
    "turns.test": None,  # first the public server, then this computer, then again the public one
}


def sh(line): subprocess.run("set -e; " + line, shell=True, check=True)


def names(s):
    """Answers questions about names, as simply as it can be done."""
    asked = 0
    while True:
        q, who = s.recvfrom(1500)
        at, parts = 12, []
        while q[at]: parts.append(q[at + 1:at + 1 + q[at]].decode()); at += 1 + q[at]
        kind = struct.unpack(">H", q[at + 1:at + 3])[0]; name = ".".join(parts).lower(); known = NAMES.get(name, [])
        if known is None:
            known = [[PUBLIC], ["127.0.0.1"]][asked % 2]; asked += kind == 1
        out = [socket.inet_pton(socket.AF_INET6 if ":" in a else socket.AF_INET, a) for a in known if (":" in a) == (kind == 28) and kind in (1, 28)]
        s.sendto(q[:2] + struct.pack(">HHHHH", 0x8180 if name in NAMES else 0x8183, 1, len(out), 0, 0) + q[12:at + 5] + b"".join(struct.pack(">HHHIH", 0xC00C, kind, 1, 0, len(a)) + a for a in out), who)


def hands_out(line):
    """Opens sockets here for whoever asks."""
    while True:
        ask = line.recv(1000)
        if not ask: return
        host, port = json.loads(ask)
        try:
            s = socket.socket(socket.AF_INET6 if ":" in host else socket.AF_INET); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            if ":" in host: s.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
            s.bind((host, port)); s.listen(512); socket.send_fds(line, [b"ok"], [s.fileno()]); s.close()
        except OSError as e: line.sendall(str(e).encode())


def six():
    """Some systems turn the newer kind of addresses off for new networks."""
    for x in ("all", "default"):
        try: open("/proc/sys/net/ipv6/conf/%s/disable_ipv6" % x, "w").write("0")
        except OSError: pass


def build(meet):
    """Runs in the new namespaces, and talks with whoever waits at that socket."""
    line = socket.socket(socket.AF_UNIX); line.connect(meet)
    ours, theirs = socket.socketpair(); far, near = socket.socketpair()
    if os.fork() == 0:
        ours.close(); far.close(); line.close()
        if ctypes.CDLL(None, use_errno=True).unshare(0x40000000): raise OSError(ctypes.get_errno(), "no network")
        six(); theirs.sendall(b"x"); assert theirs.recv(1)
        sh("ip link set lo up; ip addr add %s/24 dev cable; ip addr add %s/24 dev cable; ip addr add 2600:77:1::1/64 dev cable nodad; ip addr add %s/64 dev cable nodad; ip link set cable up" % (ROUTER, NEIGHBOUR, NEIGHBOUR6))
        sh("; ".join("ip addr add %s dev lo" % a for a in [a + "/128" for a in [PUBLIC6, UPSTAIRS6, PUBLIC64] + TUNNELS] + [a + "/32" for a in [PUBLIC] + BEYOND]))
        d = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); d.bind((ROUTER, 53)); threading.Thread(target=names, args=(d,), daemon=True).start()
        theirs.sendall(b"x"); hands_out(near); os._exit(0)
    theirs.close(); near.close(); assert ours.recv(1)
    six(); pid = open("/proc/self/task/%d/children" % os.getpid()).read().split()[0]
    sh("ip link set lo up; ip link add eth0 type veth peer name cable netns %s; ip addr add %s/24 dev eth0; ip addr add %s/64 dev eth0 nodad; ip link set eth0 up" % (pid, HOME, HOME6))
    ours.sendall(b"x"); assert ours.recv(1)
    sh("ip route add default via %s; ip -6 route add default via 2600:77:1::1" % ROUTER)
    d = tempfile.mkdtemp(prefix="bb-inter-")
    for file, text in (("/etc/resolv.conf", "nameserver %s\noptions timeout:2 attempts:1\n" % ROUTER), ("/etc/nsswitch.conf", "passwd: files\ngroup: files\nhosts: files dns\n"), ("/etc/hosts", "127.0.0.1 localhost filed.test\n::1 localhost\n")):
        file = os.path.realpath(file); f = d + "/" + os.path.basename(file)
        open(f, "w").write(text); os.chmod(f, 0o644); subprocess.run(["mount", "--bind", f, file], check=True)
    socket.send_fds(line, [b"%d" % os.getpid()], [far.fileno()]); far.close()
    hands_out(line); subprocess.run(["rm", "-r", d])


class Inter:
    def __init__(self):
        """Fails with OSError where this is not possible."""
        why, d = "", tempfile.mkdtemp(prefix="bb-meet-")
        meet = socket.socket(socket.AF_UNIX); meet.bind(d + "/s"); meet.listen(1); meet.settimeout(0.1)
        ways = [[]] if os.geteuid() == 0 else [["-U", "--map-current-user", "--keep-caps"], None]
        for way in ways:
            run = ["unshare", *way, "-nm"] if way is not None else ["sudo", "-n", "unshare", "-nm"]
            self.p = subprocess.Popen(run + [sys.executable, "-I", os.path.abspath(__file__), d + "/s"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            self.ours, fds, end = None, [], time.time() + 20
            while not self.ours and self.p.poll() is None and time.time() < end:
                try: self.ours = meet.accept()[0]
                except TimeoutError: pass
            if self.ours:
                self.ours.settimeout(20)
                try: said, fds, _, _ = socket.recv_fds(self.ours, 100, 1)
                except OSError as e: why += str(e)
                if fds: break
                self.ours.close()
            self.p.kill(); why += self.p.communicate()[1].decode()[-500:]
        meet.close(); shutil.rmtree(d)
        if not fds: raise OSError("no little internet here: " + why)
        self.far = socket.socket(fileno=fds[0]); self.pid = int(said)
        enter = ["nsenter", "-t", str(self.pid), "-n", "-m"]
        self.enter = enter if way == [] else enter + ["-U", "--preserve-credentials"] if way else ["sudo", "-n"] + enter + ["setpriv", "--reuid", str(os.getuid()), "--regid", str(os.getgid()), "--init-groups"]

    def listen(self, where, host, port=0):
        line = self.ours if where == "home" else self.far
        line.sendall(json.dumps([host, port]).encode())
        said, fds, _, _ = socket.recv_fds(line, 1000, 1)
        if not fds: raise OSError("%s, %s: %s" % (where, host, said.decode()))
        return socket.socket(fileno=fds[0])

    def command(self, words, cwd="/", env={}):
        """Entering leaves the folder and, with sudo, the environment behind."""
        return self.enter + ["env", "-i"] + ["%s=%s" % x for x in env.items()] + ["sh", "-c", 'cd "$0" && exec "$@"', cwd] + list(words)

    def end(self):
        self.ours.close(); self.far.close()
        try: self.p.wait(10)
        except subprocess.TimeoutExpired: self.p.kill()
        self.p.stderr.close()


if __name__ == "__main__": build(sys.argv[1])
