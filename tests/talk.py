"""Talks with BloodBank at a terminal, as a person would, against the stand-in service.

    python3 -I tests/talk.py BLOODBANK [WORD IN A TEST'S NAME]
"""
import fcntl, json, os, pty, re, select, shutil, signal, struct, sys, termios, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import agent as A

word = sys.argv[2] if len(sys.argv) > 2 else ""


class Terminal:
    def __init__(self, case, *args, env=None, width=80, height=24):
        self.case, self.seen = case, b""
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", height, width, 0, 0))
            os.chdir(case.project)
            try: os.execve(A.bank, [A.bank, *args], dict(case.env, TERM="xterm", **(env or {})))
            finally: os._exit(99)

    def read(self, seconds):
        if select.select([self.fd], [], [], seconds)[0]:
            try: b = os.read(self.fd, 65536)
            except OSError: return False
            self.seen += b; return bool(b)
        return True

    def wait(self, text, seconds=12):
        """Until this text comes, counted from the last time something was typed."""
        end = time.time() + seconds
        while time.time() < end:
            if text in self.text(): return True
            if not self.read(0.1): break
        raise AssertionError("never came: %r. The end of what came:\n%s" % (text, self.text()[-1500:]))

    def ready(self, seconds=12):
        """Until the line to write in is there and empty."""
        end = time.time() + seconds
        while time.time() < end:
            if self.text().endswith("› "): return
            if not self.read(0.05): break
        raise AssertionError("it never waited for the user again. The end of what came:\n" + self.text()[-1500:])

    def text(self): return re.sub(r"\x1b\[[0-9;?]*[a-zA-Z]", "", self.seen.decode("utf-8", "replace")).replace("\r", "")
    def type(self, text): self.seen = b""; os.write(self.fd, text.encode())
    def say(self, text): self.type(text); self.read(0.2); os.write(self.fd, b"\r")

    def end(self, seconds=8):
        end = time.time() + seconds
        while time.time() < end:
            pid, status = os.waitpid(self.pid, os.WNOHANG)
            if pid: return os.waitstatus_to_exitcode(status)
            self.read(0.05)
        os.kill(self.pid, signal.SIGKILL); os.waitpid(self.pid, 0)
        raise AssertionError("it did not end. The end of what came:\n" + self.text()[-1500:])


def users(case): return [x["content"] for x in case.service.seen[-1][1]["messages"] if x["role"] == "user"]

def t_talk():
    c = A.Case("talk", "chat"); t = Terminal(c, "--plain")
    t.wait("BloodBank with stand/big"); t.ready()
    t.say("hello please"); t.wait("Grüße"); t.wait("tokens in"); t.ready()
    t.say("tools please"); t.wait("write a.txt"); t.wait("2 a.txt"); t.ready()
    assert users(c)[:2] == ["hello please", "tools please"], users(c)
    t.type("\x04"); assert t.end() == 0
    t = Terminal(c, "--plain", "-c"); t.wait("Going on where you stopped"); t.ready()
    # What was said before comes back with the arrow.
    t.type("\x1b[A\x1b[A"); t.wait("hello please"); t.type("\r"); t.wait("Grüße"); t.ready()
    assert users(c) == ["hello please", "tools please", "hello please"], users(c)
    t.say("/quit"); assert t.end() == 0

def t_edit():
    c = A.Case("edit", "chat"); t = Terminal(c, "--plain", width=20); t.ready()
    t.type("hexlo\x1b[D\x1b[D\x7fl\x1b[F pleese\x7f\x7f\x7fase"); t.read(0.3)
    t.type("\x1b[200~\npasted\r\nlines \x1b[31m\x1b[201~"); t.read(0.3)
    t.type("\r"); t.wait("Grüße"); t.ready()
    assert users(c) == ["hello please\npasted\nlines [31m"], users(c)
    # A long line wraps, and nothing of it is drawn twice at the end.
    t.type("hello " + "word " * 12); t.read(0.3); t.read(0.3)
    t.type("\x03"); t.read(0.3); t.type("\x03"); t.wait("Ctrl-C again leaves"); t.ready(); t.type("\x03")
    assert t.end() == 0

def t_ask():
    c = A.Case("ask", "chat"); t = Terminal(c, "--plain"); t.ready()
    t.say("net please"); t.wait("n no > "); assert "May it" in t.text(), t.text()
    time.sleep(0.4); t.type("n"); t.wait("the user did not allow this"); t.ready()
    t.say("net please"); t.wait("n no > "); time.sleep(0.4); t.type("a"); t.wait("out\n"); t.ready()
    # Always means always here, but not for everything.
    t.say("net please"); t.wait("out\n"); assert "May it" not in t.text(); t.ready()
    t.type("\x04"); assert t.end() == 0

def t_cells():
    """Two cells want something at the same time: one question after the other, and it says who asks."""
    c = A.Case("tcells", "chat"); c.service.scripts.update({"swarm": A.swarm(A.red("one"), A.red("two")), "one": A.SCRIPTS["net"], "two": A.SCRIPTS["net"]})
    t = Terminal(c, "--plain"); t.ready(); t.say("swarm please"); t.wait("(blood cell "); first = re.search(r"blood cell (\w+)", t.text())[1]; other = {"one": "two", "two": "one"}[first]
    time.sleep(0.5); t.say("n"); t.wait("(blood cell %s)" % other); time.sleep(0.5); t.say("y"); t.wait("● " + other); t.ready()
    said = A.last_result(c.service.seen[-1][1], "completions")[0]; assert said.count("did not allow") == 1 and "## %s (red): done" % first in said, said
    t.type("\x04"); assert t.end() == 0

def t_early():
    """A y that was typed before the question came is no yes."""
    c = A.Case("early", "chat"); t = Terminal(c, "--plain"); t.ready()
    t.type("net please\ry"); t.wait("n no > "); t.read(0.6); assert "GOT" not in t.text(), t.text()
    time.sleep(0.3); t.type("n"); t.wait("the user did not allow this"); t.ready(); t.type("\x04"); assert t.end() == 0

def t_stop():
    c = A.Case("talkstop", "chat"); t = Terminal(c, "--plain"); t.ready()
    t.say("sleep please"); t.wait("shell"); time.sleep(0.5); t.type("\x03"); t.wait("Stopped"); t.ready()
    t.say("hello please"); t.wait("Grüße"); t.ready()
    assert not os.path.exists(c.project + "/never"), "went on after the stop"
    t.say("sleep please"); t.wait("shell"); time.sleep(0.3); os.kill(t.pid, signal.SIGTERM); assert t.end() == 143

def t_commands():
    c = A.Case("commands", "chat"); t = Terminal(c, "--plain"); t.ready()
    t.say("/help"); t.wait("/model [NAME]"); t.ready(); t.say("/nothing"); t.wait("There is no /nothing"); t.ready()
    t.say("/model"); t.wait("Now it is stand/big"); t.ready(); t.say("/model nowhere/x"); t.wait("nowhere"); t.ready()
    t.say("hello please"); t.wait("Grüße"); t.ready()
    t.say("/model stand/small"); t.wait("Now with stand/small"); t.ready()
    t.say("hello please"); t.wait("Grüße"); t.ready()
    b = c.service.seen[-1][1]; assert b["model"] == "small" and "You take over" in str(users(c)[0]), users(c)
    t.say("/new"); t.wait("A new conversation"); t.ready(); t.say("hello please"); t.wait("Grüße"); t.ready()
    assert users(c) == ["hello please"], users(c)
    t.say("/net"); t.wait("internet now"); t.ready(); t.say("net please"); t.wait("out\n"); assert "May it" not in t.text(); t.ready()
    t.type("\x04"); assert t.end() == 0

def t_memory():
    c = A.Case("tmemory", "chat", scripts={**A.SCRIPTS, "webkeep": [{"calls": [("fetch", A.j({"url": "URL/page"}))]}, {"calls": [A.keeps("Tea costs 3.")]}, A.echo]}); t = Terminal(c, "--plain"); t.ready()
    t.say("/memory"); t.wait("There are no notes about this project yet"); t.ready()
    t.say("/remember We ship on Fridays"); t.wait("Remembered as #1: We ship on Fridays"); t.ready(); t.say("/remember #1 We ship on Mondays"); t.wait("Changed, #1"); t.ready()
    t.say("/remember token: ghp_0123456789abcdefghijABCDEFGHIJ"); t.wait("looks like a key"); t.ready()
    t.say("/memory shipping"); t.wait("by you"); t.ready(); t.say("hello please"); t.wait("Grüße"); t.ready(); assert "We ship on Mondays" in users(c)[-1], users(c)
    t.say("hello again"); t.wait("Grüße"); t.ready(); assert users(c)[-1] == "hello again", users(c)
    # It read from the web, so the user decides.
    t.say("webkeep please"); t.wait("May it"); time.sleep(0.5); t.say("y"); t.wait("keep this for later conversations?"); t.wait("Tea costs 3."); time.sleep(0.5); t.say("y"); t.wait("Remembered as #2: Tea costs 3."); t.ready()
    t.say("/memory"); t.wait("after reading from the web"); t.ready(); t.say("/forget 2"); t.wait("Forgotten, #2"); t.ready(); t.say("/forget"); t.wait("forget which note?"); t.ready()
    t.type("\x04"); assert t.end() == 0

def t_room():
    """Settings, shake and handover, with words."""
    c = A.Case("troom", "chat").set(window=40000, output=10000); t = Terminal(c, "--plain"); t.ready()
    t.say("/set"); t.wait("cells_at_once"); t.wait("/set NAME VALUE"); t.ready()
    t.say("/set context off"); t.wait("context: off"); t.ready(); t.say("/set context 200"); t.wait("20 to 80 %"); t.ready()
    t.say("/shake"); t.wait("no old output"); t.ready(); t.say("/handover"); t.wait("Nothing was said"); t.ready()
    t.say("grow please"); t.wait("GOT", 20); t.ready(); assert "Shake" not in t.text(), t.text()
    c.service.shakes = 1; t.say("/shake"); t.wait("went out of the conversation"); t.ready(); t.say("hello please"); t.wait("Grüße"); t.ready(); assert "Shaken out" in str(c.service.seen[-1][1])
    t.say("/handover mind the tests"); t.wait("Open todos:"); t.wait("☐ run the tests"); t.ready()
    assert "The user says about it: mind the tests" in users(c)[-1], users(c)[-1][-300:]
    t.say("hello please"); t.wait("Grüße"); t.ready(); u = users(c); assert len(u) == 2 and "A file with the numbers." in u[0] and "Shaken out" not in str(c.service.seen[-1][1]), u
    # The internet, from now on.
    t.say("/set net always"); t.wait("net: always"); t.ready(); t.say("net please"); t.wait("out\n"); assert "May it" not in t.text(); t.ready()
    t.type("\x04"); assert t.end() == 0

def t_init():
    c = A.Case("tinit", "chat", scripts={"Get": [{"calls": [("write", json.dumps({"path": "AGENTS.md", "text": "The word is MARZIPAN."}))]}, {"text": "I wrote it."}], **A.SCRIPTS})
    t = Terminal(c, "init", "--plain", "mind the tests"); t.wait("I wrote it."); t.ready()
    assert "Get to know" in users(c)[0] and users(c)[0].endswith("The user adds: mind the tests"), users(c)
    t.say("/help"); t.wait("/init "); t.ready(); t.say("/new"); t.wait("A new conversation"); t.ready(); t.say("hello please"); t.wait("Grüße"); t.ready()
    assert "MARZIPAN" in str(c.service.seen[-1][1]["messages"][0])
    t.say("/init"); t.wait("I wrote it."); t.ready(); assert users(c)[-1].startswith("Get to know") and "The user adds" not in users(c)[-1]
    t.type("\x04"); assert t.end() == 0

def t_think():
    c = A.Case("talkthink", "chat"); t = Terminal(c, "--plain"); t.ready()
    def last(): return c.service.level(c.service.seen[-1][1])
    t.say("/think"); t.wait("✓ default"); t.wait("  high"); t.wait("/think LEVEL"); t.ready()
    t.say("/think xhigh"); t.wait("no thinking level xhigh"); t.ready()
    t.say("/think auto"); t.wait("picks how hard to think"); t.ready(); t.say("hello please"); t.wait("Nobody can pick"); t.wait("Grüße"); t.ready(); assert last() == "", last()
    t.say("/think high"); t.wait("the level high now"); t.ready()
    t.say("hello please"); t.wait("Grüße"); t.ready(); assert last() == "high", last()
    t.say("/new"); t.wait("A new conversation"); t.ready(); t.say("hello please"); t.wait("Grüße"); t.ready(); assert last() == "high", last()
    t.say("/model stand/small"); t.wait("no thinking level high"); t.wait("Now with"); t.ready()
    t.say("hello please"); t.wait("Grüße"); t.ready(); assert last() == "", last()
    # What the user wants does not go away because one model lacks it.
    t.say("/model stand/big"); t.wait("Now with"); t.ready(); t.say("hello please"); t.wait("Grüße"); t.ready(); assert last() == "high", last()
    t.type("\x04"); assert t.end() == 0

def t_picture():
    c = A.Case("picture", "chat"); f = c.dir + "/a shot.png"; open(f, "wb").write(A.png())
    t = Terminal(c, "--plain", env=A.wayland(c, {"image/png": A.png(30, 20)})); t.ready()
    t.type("hello \x16"); t.wait("hello [Picture 1]"); t.type("there\r"); t.wait("Grüße"); t.ready(); assert A.sizes(c) == [(30, 20)], A.sizes(c)
    t.type("\x1b[200~%s\x1b[201~" % f.replace(" ", "\\ ")); t.wait("[Picture 2]"); t.type("\x01hello \r"); t.wait("Grüße"); t.ready(); assert A.sizes(c)[-1] == (60, 40), A.sizes(c)
    t.say("/paste " + f); t.wait("› [Picture 3]"); t.type("\x01hello \r"); t.wait("Grüße"); t.ready(); assert len(A.sizes(c)) == 3, A.sizes(c)
    t.say("/paste nowhere.png"); t.wait("does not exist"); t.ready()
    t.type("\x04"); assert t.end() == 0
    t = Terminal(c, "--plain", "--picture", f, "hello to you"); t.wait("Grüße"); t.ready(); assert A.sizes(c) == [(60, 40)], A.sizes(c); t.type("\x04"); assert t.end() == 0

def t_trouble():
    c = A.Case("trouble", "chat", env={"STAND_KEY": "bad"}); t = Terminal(c, "--plain"); t.wait("BloodBank with"); t.ready()
    t.say("hello please"); t.wait("Incorrect API key"); t.ready(); t.type("\x04"); assert t.end() == 0


def main():
    bad = 0; tests = [(k[2:], v) for k, v in globals().items() if k.startswith("t_") and word in k]
    from concurrent.futures import ThreadPoolExecutor
    def one(x):
        try: x[1](); return None
        except Exception as e: return "WRONG %s: %s" % (x[0], e if isinstance(e, AssertionError) and str(e) else repr(e) + " line %d" % e.__traceback__.tb_next.tb_lineno)
    # One after another where a fork is involved would be slow, and a fork from threads is only followed by exec here.
    with ThreadPoolExecutor(4) as p:
        for r in p.map(one, tests):
            if r: bad += 1; print(r)
    print("%d tests, %d wrong" % (len(tests), bad)); shutil.rmtree(A.base, ignore_errors=True); sys.stdout.flush(); os._exit(1 if bad else 0)

if __name__ == "__main__": main()
