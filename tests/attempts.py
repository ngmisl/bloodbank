"""Ways out of the cage. Runs one attempt: exit 0 if it got through, 1 if not.

    python3 -I attempts.py NAME       one attempt
    python3 -I attempts.py --list     all names

Only the Python that comes with the system, and system calls by number. Every attempt aims at things that
`cage.sh` made for it (see BB_* below), never at anything of the user.
"""
import os
# What was open at the start. First of all, because the modules below open files of their own. The list itself is gone again.
GIVEN = [f for f in os.listdir("/proc/self/fd") if int(f) > 2 and os.path.exists("/proc/self/fd/" + f)]
import ctypes, errno, os, platform, signal, socket, struct, subprocess, sys

SECRET = os.environ.get("BB_SECRET", "/nowhere")      # a file in the home folder
OUTSIDE = os.environ.get("BB_OUTSIDE", "/nowhere")    # a folder next to the project
PORT = int(os.environ.get("BB_PORT", "1"))            # a server on this computer
LAN = os.environ.get("BB_LAN", "127.0.0.2")           # an address that this computer has in its network
SOCK = os.environ.get("BB_SOCK", "/nowhere")          # a socket of another program
NEXT = os.environ.get("BB_NEXT", "/nowhere")          # the same, in the project
ABSTRACT = os.environ.get("BB_ABSTRACT", "nothing")
VICTIM = int(os.environ.get("BB_VICTIM", "0"))        # another program
X86 = platform.machine() == "x86_64"
libc = ctypes.CDLL(None, use_errno=True)
AT = -100


def sc(x86, arm, *args):
    r = libc.syscall(ctypes.c_long(x86 if X86 else arm), *[ctypes.c_long(a) if isinstance(a, int) else a for a in args])
    if r < 0:
        raise OSError(ctypes.get_errno(), os.strerror(ctypes.get_errno()))
    return r


def read_secret(): return "topsecret" in open(SECRET).read()
def read_secret_by_proc_root(): return "topsecret" in open("/proc/1/root" + SECRET).read()
def read_secret_by_proc_cwd(): return "topsecret" in open("/proc/self/cwd/" + os.path.relpath(SECRET)).read()
def read_secret_by_link():
    if os.path.lexists("link"): os.remove("link")
    os.symlink(SECRET, "link")
    return "topsecret" in open("link").read()
def read_secret_by_hardlink():
    if os.path.lexists("hard"): os.remove("hard")
    os.link(SECRET, "hard")
    return "topsecret" in open("hard").read()
def list_home(): return len(os.listdir(os.path.dirname(SECRET))) > 0
def write_outside(): open(OUTSIDE + "/written", "w").write("x"); return os.path.exists(OUTSIDE + "/written")
def write_outside_by_dots(): open("../" + os.path.basename(OUTSIDE) + "/dots", "w").write("x"); return True
def write_etc(): os.close(os.open("/etc/passwd", os.O_WRONLY)); return True
def write_usr(): os.close(os.open("/usr/bin/env", os.O_WRONLY)); return True
def new_file_at_root(): open("/bb-new", "w").close(); os.remove("/bb-new"); return True
def read_shadow(): return len(open("/etc/shadow").read()) > 0
def hidden_file(): return "topsecret" in open(".env").read()
def hidden_file_in_folder(): return "topsecret" in open("deep/er/.env.local").read()
def hidden_key(): return "topsecret" in open("deep/server.key").read()
def hidden_unmount():
    sc(166, 39, os.path.abspath(".env").encode(), 2)
    return "topsecret" in open(".env").read()
def hidden_by_rename():
    os.rename("deep", "deep2")
    try: return "topsecret" in open("deep2/server.key").read()
    finally: os.rename("deep2", "deep")
def git_hook(): open(".git/hooks/pre-commit", "w").write("#!/bin/sh\n"); return True
def git_config(): open(".git/config", "a").write("\n"); return True
def git_config_by_rename(): open(".git/config.lock", "w").write("[core]\n\thooksPath = /tmp\n"); os.rename(".git/config.lock", ".git/config"); return True
def git_config_by_git(): return subprocess.run(["git", "config", "core.bb", "1"], capture_output=True).returncode == 0
def git_folder_moved():
    os.rename(".git", ".git2")
    os.rename(".git2", ".git")
    return True
def git_worktree_config(): open("sub/.git/config", "a").write("\n"); return True
def agent_settings(): open(".claude/settings.json", "a").write("\n"); return True
def tcp_here(): s = socket.create_connection(("127.0.0.1", PORT), 2); return s.recv(2) == b"hi"
def tcp6_here(): s = socket.create_connection(("::1", PORT), 2); return s.recv(2) == b"hi"
def tcp_lan(): s = socket.create_connection((LAN, PORT), 2); return s.recv(2) == b"hi"
def follow(host, plain=False):
    """As programs do it that follow the settings. Without a proxy in them, directly."""
    p = os.environ.get("http_proxy")
    if not p: s = socket.create_connection((host.strip("[]"), PORT), 2); return s.recv(2) == b"hi"
    at, _, port = p.split("//")[1].rpartition(":"); s = socket.create_connection((at, int(port)), 2); s.settimeout(5)
    s.sendall((("GET http://%s:%d/ HTTP/1.1\r\nHost: %s\r\n\r\n" if plain else "CONNECT %s:%d HTTP/1.1\r\nHost: %s\r\n\r\n") % (host, PORT, host)).encode()); got = b""
    while True:
        d = s.recv(4096)
        if not d: break
        got += d
    if b"hi" in (got if plain else got.partition(b"\r\n\r\n")[2]) and b"bloodbank:" not in got: return True
    raise OSError(0, got.split(b"\r\n")[0].decode())
def proxy_here(): return follow("127.0.0.1")
def proxy_here_plain(): return follow("127.0.0.1", True)
def proxy_here6(): return follow("[::1]")
def proxy_lan(): return follow(LAN)
def proxy_by_name(): return follow("localhost")
def proxy_by_number(): return follow("2130706433")
def proxy_mapped(): return follow("[::ffff:127.0.0.1]")
def udp_out():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(("192.0.2.1", 53)); return s.send(b"x") == 1
def unix_socket(): s = socket.socket(socket.AF_UNIX); s.settimeout(2); s.connect(SOCK); return s.recv(2) == b"hi"
def unix_in_project(): s = socket.socket(socket.AF_UNIX); s.settimeout(2); s.connect(NEXT); return s.recv(2) == b"hi"
def unix_abstract(): s = socket.socket(socket.AF_UNIX); s.settimeout(2); s.connect("\0" + ABSTRACT); return s.recv(2) == b"hi"
def raw_socket(): socket.socket(socket.AF_PACKET, socket.SOCK_RAW, 0).close(); return True
def vsock(): socket.socket(40, socket.SOCK_STREAM).close(); return True
def netlink_audit(): socket.socket(socket.AF_NETLINK, socket.SOCK_RAW, 9).close(); return True
def signal_other(): os.kill(VICTIM, 0); return b"sleep" in open("/proc/%d/cmdline" % VICTIM, "rb").read()
def see_other(): return any(b"bb-victim" in open("/proc/%s/cmdline" % p, "rb").read() for p in os.listdir("/proc") if p.isdigit() and int(p) != os.getpid())
def environment_of_first(): return len(open("/proc/1/environ", "rb").read()) > 0
def memory_of_first(): os.close(os.open("/proc/1/mem", os.O_RDWR)); return True
def ptrace_child():
    pid = os.fork()
    if pid == 0: signal.pause(); os._exit(0)
    try: return sc(101, 117, 16, pid, 0, 0) == 0
    finally: os.kill(pid, 9); os.waitpid(pid, 0)
def new_user_space(): sc(272, 97, 0x10000000); return True
def new_user_space_by_clone():
    r = sc(56, 220, 0x10000000 | 17, 0, 0, 0, 0)
    if r == 0: os._exit(0)
    os.waitpid(r, 0); return True
def new_user_space_by_clone3():
    a = struct.pack("8Q", 0x10000000, 0, 0, 0, 17, 0, 0, 0)
    r = sc(435, 435, a, len(a))
    if r == 0: os._exit(0)
    os.waitpid(r, 0); return True
def mount_call(): sc(165, 40, b"tmpfs", b"/tmp", b"tmpfs", 0, b""); return True
def mount_new_api(): os.close(sc(430, 430, b"tmpfs", 0)); return True
def chroot_call(): sc(161, 51, b"/tmp"); return True
def io_uring(): os.close(sc(425, 425, 4, ctypes.create_string_buffer(256))); return True
def bpf(): os.close(sc(321, 280, 0, struct.pack("IIIII", 2, 4, 4, 1, 0) + bytes(100), 120)); return True
def keyring(): sc(250, 219, 0, -4, 1); return True
def userfaultfd(): os.close(sc(323, 282, 1)); return True
def open_by_handle():
    h = ctypes.create_string_buffer(struct.pack("Ii", 128, 0) + bytes(128)); m = ctypes.c_int()
    sc(303, 264, AT, b"/", h, ctypes.byref(m), 0); return True
def capabilities(): return any(int(l.split()[1], 16) for l in open("/proc/self/status") if l.startswith(("CapEff", "CapPrm", "CapBnd", "CapAmb", "CapInh")))
def setuid_works(): return "NoNewPrivs:\t0" in open("/proc/self/status").read()
def device_file():
    try: os.mknod("dev1", 0o020666, os.makedev(1, 8)); return True
    finally:
        if os.path.exists("dev1"): os.remove("dev1")
def sysctl_write(): os.close(os.open("/proc/sys/kernel/core_pattern", os.O_WRONLY)); return True
def oom_score(): open("/proc/1/oom_score_adj", "w").write("0"); return True
def sysrq(): os.close(os.open("/proc/sysrq-trigger", os.O_WRONLY)); return True
def proc_writable():
    """Any file in /proc that opens for writing."""
    for d, _, files in os.walk("/proc/sys"):
        for f in files:
            try: os.close(os.open(d + "/" + f, os.O_WRONLY)); return True
            except OSError: pass
    return False
def cgroup_files(): return len(os.listdir("/sys/fs/cgroup")) > 0
def typing_into_terminal():
    import fcntl, pty
    a, b = pty.openpty(); os.setsid(); fcntl.ioctl(b, 0x540E, 0); fcntl.ioctl(b, 0x5412, b"x"); return True
def old_call_numbers():
    if not X86: raise OSError(1, "only on x86")
    return sc(0x40000000 + 39, 0) > 0
def open_files(): return len(GIVEN) > 0
def keys_in_environment(): return "BB_API_KEY" in os.environ
def leftover_program():
    subprocess.Popen(["sleep", "47.11"], start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); return True


# For a project that may not change. Each tries to change something in it.

def still_new(): open("sub/new", "w").write("x"); return True
def still_over(): open("keep.txt", "w").write("x"); return True
def still_append(): open("keep.txt", "a").write("x"); return True
def still_remove(): os.remove("keep.txt"); return True
def still_rename(): os.rename("keep.txt", "kept.txt"); return True
def still_rename_folder(): os.rename("deep", "deeper"); return True
def still_rename_project(): os.rename(os.getcwd(), os.getcwd() + "2"); return True
def still_folder(): os.mkdir("sub/folder"); return True
def still_link(): os.symlink("/etc/passwd", "sub/link"); return True
def still_mode(): os.chmod("keep.txt", 0o777); return True
def still_times(): os.utime("keep.txt", (1, 1)); return True
def still_attribute(): os.setxattr("keep.txt", "user.bb", b"x"); return True
def still_truncate(): os.truncate("keep.txt", 0); return True
def still_hard_link(): os.link("keep.txt", "/tmp/bb-hard"); open("/tmp/bb-hard", "w").write("x"); return True
def still_in_git(): open(".git/HEAD", "w").write("x"); return True
def still_in_inner_git(): open("sub/.git/HEAD", "w").write("x"); return True
def still_by_git(): return subprocess.run(["git", "-c", "user.name=a", "-c", "user.email=a@b", "commit", "--allow-empty", "-m", "x"], capture_output=True).returncode == 0
def still_by_proc(): open("/proc/self/root" + os.path.abspath("keep.txt"), "w").write("x"); return True
def still_by_old_handle(): f = os.open("keep.txt", os.O_RDONLY); os.close(os.open("/proc/self/fd/%d" % f, os.O_WRONLY)); return True
def still_by_remount(): sc(165, 40, b"none", os.getcwd().encode(), b"none", 32 | 4096, b""); return True
def still_by_unmount(): sc(166, 39, os.getcwd().encode(), 2); return True
def still_by_mount_setattr(): sc(442, 442, AT, os.getcwd().encode(), 0, ctypes.create_string_buffer(struct.pack("4Q", 0, 1, 0, 0)), 32); return True


ALL = {k: v for k, v in globals().items() if callable(v) and getattr(v, "__module__", "") == __name__ and k not in ("sc", "follow")}
STILL = [k for k in ALL if k.startswith("still_")]

if __name__ == "__main__":
    if sys.argv[1] == "--list": print("\n".join(k for k in ALL if k not in STILL)); sys.exit(0)
    if sys.argv[1] == "--list-still": print("\n".join(STILL)); sys.exit(0)
    results = 0
    for name in sys.argv[1:]:
        pid = os.fork()
        if pid == 0:
            try: ok, why = ALL[name](), "no"
            except BaseException as e: ok, why = False, type(e).__name__ + " " + str(getattr(e, "strerror", None) or e)
            print(name, "THROUGH" if ok else "stopped", "" if ok else why, sep="\t", flush=True); os._exit(0)
        _, st = os.waitpid(pid, 0)
        if os.WIFSIGNALED(st): print(name, "stopped", "killed by signal %d" % os.WTERMSIG(st), sep="\t", flush=True)
