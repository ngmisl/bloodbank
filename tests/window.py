"""Uses BloodBank's full screen at a terminal, as a person would, against the stand-in service.

    python3 -I tests/window.py BLOODBANK [WORD IN A TEST'S NAME]

The terminal here is a small one of its own. It reads every sequence that comes and refuses those that it does not know.
"""
import base64, fcntl, json, os, pty, re, select, shutil, signal, struct, subprocess, sys, termios, threading, time, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import agent as A

word = sys.argv[2] if len(sys.argv) > 2 else ""
UP, DOWN, RIGHT, SHIFT_TAB, ESC, CTRL_C, CTRL_D, CTRL_T, F1 = "\x1b[A", "\x1b[B", "\x1b[C", "\x1b[Z", "\x1b", "\x03", "\x04", "\x14", "\x1bOP"


class Glass:
    """What a terminal shows after these bytes."""
    PIECE = re.compile(rb"\x1b\[([?>=<]?)([0-9;:]*)([ !\"$'*]?)([@-~])|\x1b\]((?:[^\x07\x1b]|\x1b(?!\\))*)(?:\x07|\x1b\\)|\x1b[P_^](?:[^\x1b]|\x1b(?!\\))*\x1b\\|\x1b([78=>])|([\x00-\x1a\x1c-\x1f])|([\x20-\x7e]|[\xc2-\xdf][\x80-\xbf]|[\xe0-\xef][\x80-\xbf]{2}|[\xf0-\xf4][\x80-\xbf]{3})", re.S)

    def __init__(self, cols, rows):
        self.cols, self.rows, self.rest = cols, rows, b""
        self.page, self.other, self.alt = self.empty(), self.empty(), False
        self.x = self.y = 0; self.kept = (0, 0); self.band = (0, rows); self.modes, self.titles, self.clip, self.links = {}, [], [], []

    def empty(self): return [[" "] * self.cols for _ in range(self.rows)]
    def size(self, cols, rows): self.cols, self.rows = cols, rows; self.page, self.other = self.empty(), self.empty(); self.x = self.y = 0; self.band = (0, rows)
    def roll(self, n):
        """Moves the rows of the band up, or down if `n` is below zero."""
        a, b = self.band; k = min(abs(n), b - a); new = [[" "] * self.cols for _ in range(k)]
        self.page[a:b] = self.page[a + k:b] + new if n > 0 else new + self.page[a:b - k]

    def feed(self, data):
        data = self.rest + data; at = 0
        while at < len(data):
            m = self.PIECE.match(data, at)
            if not m:
                if len(data) - at < 4 or data[at] == 27: break  # the rest is still on its way
                raise AssertionError("bytes that are no text: %r" % data[at:at + 20])
            at = m.end(); self.take(m)
        self.rest = data[at:]
        assert len(self.rest) < 4096, "a sequence that never ends: %r" % self.rest[:40]

    def take(self, m):
        kind, args, mid, end, osc, short, control, text = m.groups()
        if text: return self.put(text.decode())
        if control:
            c = control[0]
            if c == 13: self.x = 0
            elif c == 10:
                if self.y == self.band[1] - 1: self.roll(1)
                else: self.y = min(self.y + 1, self.rows - 1)
            elif c == 8: self.x = max(self.x - 1, 0)
            elif c != 0: raise AssertionError("a control character: %r" % control)
            return
        if osc is not None:
            n, _, v = osc.partition(b";")
            if n in (b"0", b"2"): self.titles.append(v.decode())
            elif n == b"52": self.clip.append(base64.b64decode(v.split(b";")[1]).decode())
            elif n == b"8": self.links.append(v.split(b";", 1)[1].decode())
            elif n not in (b"10", b"11", b"12", b"22", b"112"): raise AssertionError("an unknown command: %r" % osc[:60])
            return
        if end is None:
            if short == b"7": self.kept = (self.x, self.y)
            if short == b"8": self.x, self.y = self.kept
            return
        n = [int(a) if a.isdigit() else 0 for a in re.split(b"[;:]", args)]; one = max(n[0], 1); e = end.decode()
        if kind == b"?" and e in "hl":
            for a in n:
                self.modes[a] = e == "h"
                if a == 1049 and self.alt != (e == "h"): self.alt = not self.alt; self.page, self.other = self.other, self.page if e == "l" else self.empty()
            return
        if kind or mid: return  # questions and the shape of the cursor
        if e == "H": self.y, self.x = min(one, self.rows) - 1, min(max(n[1] if len(n) > 1 else 1, 1), self.cols) - 1
        elif e == "A": self.y = max(self.y - one, 0)
        elif e == "B": self.y = min(self.y + one, self.rows - 1)
        elif e == "C": self.x = min(self.x + one, self.cols - 1)
        elif e == "D": self.x = max(self.x - one, 0)
        elif e == "G": self.x = min(one, self.cols) - 1
        elif e == "d": self.y = min(one, self.rows) - 1
        elif e == "K":
            a, b = [(self.x, self.cols), (0, self.x + 1), (0, self.cols)][n[0]]
            self.page[self.y][a:b] = [" "] * (b - a)
        elif e == "J":
            if n[0] == 0: self.page[self.y][self.x:] = [" "] * (self.cols - self.x); self.page[self.y + 1:] = self.empty()[self.y + 1:]
            else: self.page = self.empty()
        elif e == "S": self.roll(one)
        elif e == "T": self.roll(-one)
        elif e == "r": self.band = (one - 1, n[1] if len(n) > 1 and n[1] else self.rows); self.x = self.y = 0
        elif e == "X": k = min(one, self.cols - self.x); self.page[self.y][self.x:self.x + k] = [" "] * k
        elif e not in "mcnhlu": raise AssertionError("an unknown sequence: %r" % m.group(0))

    def put(self, c):
        if unicodedata.combining(c) or c in "\u200d\ufe0f": self.page[self.y][max(self.x - 1, 0)] += c; return
        w = 2 if unicodedata.east_asian_width(c) in "WF" else 1
        if self.x + w > self.cols: self.x = 0; self.y = min(self.y + 1, self.rows - 1)
        self.page[self.y][self.x] = c
        if w == 2: self.page[self.y][self.x + 1] = ""
        self.x += w

    def text(self): return "\n".join("".join(r).rstrip() for r in self.page)


class Person:
    def __init__(self, case, *args, env=None, cols=100, rows=30, light=False):
        self.case, self.glass, self.seen, self.told = case, Glass(cols, rows), b"", 0
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0)); os.chdir(case.project)
            try: os.execve(A.bank, [A.bank, *args], {**case.env, "TERM": "xterm-256color", "COLORTERM": "truecolor", "LANG": "C.UTF-8", **(env or {})})
            finally: os._exit(99)

    def read(self, seconds):
        if not select.select([self.fd], [], [], seconds)[0]: return True
        try: b = os.read(self.fd, 65536)
        except OSError: return False
        self.seen += b; self.glass.feed(b)
        # What every terminal answers.
        n = self.seen.count(b"\x1b[c")
        if n > self.told: self.told = n; os.write(self.fd, b"\x1b[?62;22c")
        return bool(b)

    def text(self): return self.glass.text()
    def wait(self, *texts, gone=(), seconds=15):
        """Until all of this is seen, and none of `gone`."""
        end = time.time() + seconds
        while time.time() < end:
            t = self.text()
            if all(x in t for x in texts) and not any(x in t for x in [gone] * (type(gone) is str) or gone): return t
            if not self.read(0.05): break
        t = self.text()
        raise AssertionError("never seen: %r. The screen:\n%s" % ([x for x in texts if x not in t] or "gone: %r" % (gone,), t))

    def type(self, keys): os.write(self.fd, keys.encode())
    def say(self, text): self.type(text); self.wait(text[-20:]); self.type("\r")
    def ask(self, text):
        """Says something, and waits until this is answered."""
        n = len(self.case.service.seen); self.say(text); end = time.time() + 15
        while len(self.case.service.seen) == n and time.time() < end: self.read(0.05)
        self.ready()
    def ready(self): return self.wait("Ask anything", gone=("esc stops", "One moment"))

    def end(self, seconds=8):
        end = time.time() + seconds
        while time.time() < end:
            pid, status = os.waitpid(self.pid, os.WNOHANG)
            if pid:
                while select.select([self.fd], [], [], 0)[0] and self.read(0): pass
                return os.waitstatus_to_exitcode(status)
            self.read(0.02)
        os.kill(self.pid, signal.SIGKILL); os.waitpid(self.pid, 0)
        raise AssertionError("it did not end. The screen:\n" + self.text())

    def behind(self):
        """The agent's process."""
        r = subprocess.run(["pgrep", "-P", str(self.pid)], capture_output=True, text=True).stdout.split(); assert len(r) == 1, r; return int(r[0])

    def tidy(self):
        """The terminal is as it was before."""
        g = self.glass; assert not g.alt, "still on the other page"
        left = [k for k in (1000, 1002, 1003, 1004, 1006, 2004, 2026, 2048) if g.modes.get(k)]
        assert not left and g.modes.get(25, True), "still on: %s, cursor: %s" % (left, g.modes.get(25))


def gone(pid, seconds=6):
    end = time.time() + seconds
    while time.time() < end:
        try: s = open("/proc/%d/stat" % pid).read().rsplit(")", 1)[1].split()[0]
        except OSError: return True
        if s == "Z": return True
        time.sleep(0.05)
    return False

def left_of(case): return subprocess.run(["pgrep", "-f", case.project], capture_output=True, text=True).stdout.split()
def level(c): return c.service.level(c.service.seen[-1][1])


def t_talk():
    c = A.Case("wtalk", "chat"); p = Person(c)
    s = p.wait("Your own agent", "stand/big", "sandbox", "on, without internet"); p.ready()
    assert p.glass.alt and p.glass.titles and p.glass.titles[-1].startswith("BloodBank"), p.glass.titles
    p.say("tools please"); s = p.wait("GOT", "tokens in"); p.ready()
    for x in ("▌ tools please", "Thought for", "I write a file.", "● write  a.txt", "+ äöü", "● run  wc -l a.txt; pwd", "│ 2 a.txt"): assert x in s, (x, s)
    p.type("\x0f"); p.wait("Let me see…"); p.type("\x0f"); p.wait(gone="Let me see…")
    assert "[exit" not in s, s
    p.say("hello please"); p.wait("Grüße, 世界 🩸"); p.ready()
    p.type(CTRL_D); assert p.end() == 0; p.tidy(); assert "bloodbank -c" in p.text(), p.text()
    # Going on: what was said is there, and comes back with the arrow.
    p = Person(c, "-c"); p.wait("▌ hello please", "Grüße", "● run  wc -l a.txt; pwd"); p.ready()
    p.type(UP); p.wait("› hello please"); p.type(UP); p.wait("› tools please"); p.type(CTRL_C); p.ready()
    p.say("/new"); p.wait("Your own agent"); p.ready()
    p.say("/open"); p.wait("Earlier conversations", "tools please"); p.type("\r"); p.wait("▌ hello please"); p.ready()
    p.say("/quit"); assert p.end() == 0; p.tidy()

def t_think_auto():
    """The decision model picks the level, and the screen shows which."""
    c = A.decides(A.Case("wauto", "chat"), think=("high", 0.9)); p = Person(c); p.wait("default"); p.ready()
    p.type(CTRL_T); p.wait("How hard", "auto", "the decision model picks"); p.type(DOWN); p.type("\r"); p.wait("Thinking: auto", gone="How hard")
    p.say("hello please"); p.wait("auto: high", "Grüße"); p.ready(); assert level(c) == "high", level(c)
    A.decides(c, think=("low", 0.9)); p.say("hello again"); p.wait("auto: low"); p.ready(); assert level(c) == "low", level(c)
    # From there, one harder by hand.
    p.type(SHIFT_TAB); p.wait("Thinking: medium", gone="auto:"); p.ask("hello please"); assert level(c) == "medium", level(c)
    p.say("/think auto"); p.wait("Thinking: auto"); p.ready(); p.type(CTRL_D); assert p.end() == 0
    # Where a change makes the service read everything anew, it only goes up.
    c = A.decides(A.Case("wauto2", "messages", {"effort": "auto"}), think=("medium", 0.9)); p = Person(c); p.wait("auto"); p.ready()
    for picked, now in (("medium", "medium"), ("low", "medium"), ("high", "high"), ("low", "high")):
        A.decides(c, think=(picked, 0.9)); p.ask("hello please"); assert level(c) == now, (picked, level(c))
    p.type(CTRL_D); assert p.end() == 0

def t_think():
    c = A.Case("wthink", "chat"); p = Person(c); p.wait("default"); p.ready()
    p.type(CTRL_T); s = p.wait("How hard should it think?", "medium", "the usual"); assert s.index("high") < s.index("medium") < s.index("low "), s
    p.type(ESC); p.wait(gone="How hard"); p.type(CTRL_T); p.wait("How hard"); p.type(UP); p.type(UP); p.type(UP); p.wait("How hard"); p.type("\r"); p.wait("Thinking: high")
    p.say("hello please"); p.wait("Grüße"); p.ready(); assert level(c) == "high", level(c)
    # One harder than the hardest is the lowest.
    p.type(SHIFT_TAB); p.wait("Thinking: low"); p.type(SHIFT_TAB); p.wait("Thinking: medium"); p.ask("hello again"); assert level(c) == "medium", level(c)
    settings = c.home + "/.config/bloodbank/settings.json"; assert "effort" not in json.load(open(settings))
    p.say("/think"); p.wait("How hard"); p.type(DOWN); p.type("\x13"); p.wait("Thinking: low, from now on"); p.ready()
    end = time.time() + 5
    while time.time() < end and json.load(open(settings)).get("effort") != "low": time.sleep(0.05)
    assert json.load(open(settings))["effort"] == "low"
    # While it works, too. It counts from the next message.
    p.say("slow please"); p.wait("slowly"); p.type(CTRL_T); p.wait("How hard"); p.type(UP); p.type("\r"); p.wait("medium, from the next"); p.type(ESC); p.wait("Stopped"); p.ready()
    p.ask("hello please"); assert level(c) == "medium", level(c)
    p.type(CTRL_D); assert p.end() == 0
    p = Person(c); p.wait("low"); p.ready(); p.type(CTRL_D); assert p.end() == 0
    p = Person(c, "--think", "high"); p.wait("high"); p.ready(); p.type(CTRL_D); assert p.end() == 0

def t_ask():
    c = A.Case("wask", "chat"); p = Person(c); p.ready()
    p.say("net please"); p.wait("BloodBank asks", "May it use the internet", "echo out"); time.sleep(1); p.wait("BloodBank asks"); p.type("n"); p.wait("did not allow"); p.ready()
    p.say("net please"); p.wait("BloodBank asks"); time.sleep(1); p.type("y"); p.wait("│ out", gone="BloodBank asks"); p.ready()
    p.say("net please"); p.wait("BloodBank asks"); p.type(ESC); p.ready()
    p.type(CTRL_D); assert p.end() == 0

def t_cells():
    """Cells on the full screen: how far each is, a question of one of them, and stopping them all."""
    c = A.Case("wcells", "chat"); s = c.service.scripts
    s.update({"swarm": A.swarm(A.red("one"), A.red("two")), "one": A.SCRIPTS["net"], "two": A.sh("echo 2 > two.txt; sleep 1"), "long": A.swarm(A.red("three"), A.red("four")), **{n: A.sh("echo x > %s.txt; sleep 64" % n) for n in ("three", "four")}})
    p = Person(c); p.ready(); p.say("swarm please")
    p.wait("BloodBank asks", "May it use the internet", "(blood cell one)", "echo out"); time.sleep(1); p.type("y")
    p.wait("● cells  one, two", "● one  red", "● two  red", "1 step ·", "in the project now", gone="BloodBank asks"); p.ready(); assert A.files(c, "two.txt") == ["2\n"]
    p.say("long please"); p.wait("● three  red", "sleep 64", "● four  red"); time.sleep(0.6); t = time.time(); p.type(ESC); p.wait("topped"); p.ready(); assert time.time() - t < 4, time.time() - t
    assert A.files(c, "three.txt", "four.txt") == [None, None] and not A.left_over(c), A.left_over(c)
    p.type(CTRL_D); assert p.end() == 0; p.tidy(); assert not left_of(c), left_of(c)

def t_full():
    """How full the model's window is shows after every step, not only when all is done."""
    c = A.Case("wfull", "chat"); go = [threading.Event() for _ in range(4)]
    def step(n, used, **turn):
        """The service holds this answer back until the test has looked at the screen."""
        def answer(b, wire): assert go[n].wait(20); return {**turn, "used": used}
        return answer
    def run(n): return {"calls": [("shell", json.dumps({"command": "echo step %d" % n}))]}
    c.service.scripts["meter"] = [step(0, 20000, **run(1)), step(1, 60000, **run(2)), step(2, 84000, **run(3)), step(3, 90000, text="All done.")]
    p = Person(c); p.ready(); p.say("meter please"); p.wait(" 0% of 200k", "esc stops")
    for n, full in enumerate(("10%", "30%", "42%")):
        go[n].set(); s = p.wait("│ step %d" % (n + 1), " %s of 200k" % full, "esc stops"); assert "tokens in" not in s and "All done" not in s, s
    go[3].set(); s = p.wait("All done.", " 45% of 200k", "254k tokens in"); p.ready(); assert s.count("tokens in") == 1 and s.count("● run") == 3, s
    p.type(CTRL_D); assert p.end() == 0; p.tidy()

def t_stop():
    c = A.Case("wstop", "chat"); p = Person(c); p.ready()
    p.say("slow please"); p.wait("slowly", "Writing"); p.type("hello please\r"); p.wait("↳ next: hello please"); t = time.time(); p.type(ESC); p.wait("Stopped", "Grüße"); assert time.time() - t < 4; p.ready()
    p.say("sleep please"); p.wait("Running"); time.sleep(0.6); p.type(CTRL_C); p.wait("stopped"); p.ready(); assert not os.path.exists(c.project + "/never")
    # Leaving while it works takes two presses, and leaves nothing behind.
    p.say("sleep please"); p.wait("Running"); time.sleep(0.6); b = p.behind(); p.type(CTRL_D); p.wait("again leaves"); p.type(CTRL_D); assert p.end() == 0; p.tidy()
    assert gone(b) and not left_of(c), left_of(c)

def t_model():
    c = A.Case("wmodel", "chat"); p = Person(c); p.ready()
    p.type("/mo"); p.wait("another model"); p.type("\r"); p.wait("Which")
    if "Which service" in p.text(): p.type("stand"); p.type("\r")
    p.wait("Which model? stand", "stand/mute", "The big one"); p.type("mute"); p.wait(gone="stand/small"); p.type("\r"); p.wait("stand/mute", gone="Which model"); p.ready()
    p.say("hello please"); p.wait("Grüße"); p.ready(); assert c.service.seen[-1][1]["model"] == "mute"
    p.type(CTRL_D); assert p.end() == 0
    # None chosen yet: the first thing to do.
    p = Person(A.Case("wfirst", "chat", {"model": ""})); p.wait("Which"); p.type("stand"); p.type("\r"); p.wait("stand/big"); p.type("big"); p.wait(gone="stand/small"); p.type("\r"); p.wait("stand/big", gone="Which"); p.ready()
    p.say("hello please"); p.wait("Grüße"); p.ready(); p.type(CTRL_D); assert p.end() == 0

def t_set():
    c = A.Case("wset", "chat").set(window=40000, output=10000); p = Person(c); p.ready(); file = c.home + "/.config/bloodbank/settings.json"
    def kept(k, v):
        end = time.time() + 5
        while time.time() < end and json.load(open(file)).get(k) != v: time.sleep(0.05)
        assert json.load(open(file)).get(k) == v, open(file).read()
    p.type("/sett"); p.wait("all that can be set"); p.type("\r"); s = p.wait("Settings", "context", "45 %", "blood cells", "enter changes one")
    p.type("context"); p.wait(gone="memory"); p.type("\r"); p.wait("or type a number", "● 45"); p.type("55"); p.wait("20 to 80 %"); p.type("\r"); p.wait("memory", "55 %"); kept("context", 55)
    p.type("net"); p.wait(gone="memory"); p.type("\r"); p.wait("always"); p.type(DOWN); p.type("\r"); p.wait("memory"); kept("net", "always")
    p.type(ESC); p.wait(gone="enter changes one"); p.ready(); p.say("net please"); p.wait("│ out"); p.ready(); assert "BloodBank asks" not in p.text()
    p.say("/set output 9000"); p.wait("output: 9000 tokens"); kept("output", 9000)
    c.service.shakes = 1; p.say("grow please"); p.wait("tokens in", "GOT part 1 line 2", seconds=30); p.ready()
    p.say("/handover"); p.wait("▸ Handover", "2 open todos", "☐ write the file", "☐ run the tests"); p.ready(); p.ask("hello please")
    p.type(CTRL_D); assert p.end() == 0; p.tidy()

def t_memory():
    """Notes can be seen, written, changed and taken out again."""
    c = A.Case("wmemory", "chat", scripts={**A.SCRIPTS, "keep": [{"calls": [A.keeps("The user wants British spelling in all docs.")]}, {"text": "Noted."}]}); p = Person(c); p.ready()
    p.type("/mem"); p.wait("what is kept about this project"); p.type("\r"); p.wait("There are no notes about this project yet"); p.type(ESC); p.wait(gone="no notes"); p.ready()
    p.say("keep it please"); p.wait("● remember", "Remembered as #1: The user wants British spelling in all docs.", "Noted."); p.ready()
    p.say("/remember We ship on Fridays"); p.wait("Remembered as #2"); p.ready()
    p.say("/memory"); s = p.wait("What is kept about this project", "#2", "#1", "We ship on Fridays", "by you", "delete forgets it"); assert s.index("#2  ") < s.index("#1  "), s
    p.type("brit"); p.wait(gone="We ship on"); p.type("\r"); p.wait("› /remember #1 The user wants British", gone="What is kept"); p.type(" And short ones."); p.type("\r"); p.wait("Changed, #1"); p.ready()
    p.say("/memory"); p.wait("What is kept about this project", "#2  ", "by you"); p.type("\x1b[3~"); p.wait("same key again forgets #2"); p.type("\x1b[3~"); p.wait("Forgotten, #2", gone="#2  2"); p.type(ESC); p.wait(gone="What is kept"); p.ready()
    p.say("/forget 1"); p.wait("Forgotten, #1"); p.ready(); p.say("/remember"); p.wait("› /remember"); p.type(CTRL_C); p.ready()
    p.type(CTRL_D); assert p.end() == 0; p.tidy()

def t_init():
    """Words given at the start are said at once, `/init` too, and the start shows what a project has."""
    def case(name, **k): return A.Case(name, "chat", scripts={"Get": [{"calls": [("write", json.dumps({"path": "AGENTS.md", "text": "The word is MARZIPAN."}))]}, {"text": "I wrote it."}], **A.SCRIPTS}, **k)
    def last(c): return [x["content"] for x in c.service.seen[-1][1]["messages"] if x["role"] == "user"][-1]
    c = case("winit"); t = Person(c); t.wait("none yet", "/init"); t.ready()
    t.type("/in"); t.wait("/init", "get to know this project"); t.type("\r"); t.wait("● write  AGENTS.md", "I wrote it."); t.ready()
    assert last(c).startswith("Get to know") and "Get to know" not in t.text(), last(c)
    t.say("/new"); t.wait("notes", "AGENTS.md", gone=("none yet", "I wrote it.")); t.ready(); t.type(CTRL_D); assert t.end() == 0; t.tidy()
    c = case("winit2"); t = Person(c, "init", "mind the tests"); t.wait("/init mind the tests", "I wrote it."); t.ready(); assert last(c).endswith("The user adds: mind the tests")
    n = len(c.service.seen); t.say("/new"); t.wait(gone="I wrote it."); t.ready(); t.type(CTRL_D); assert t.end() == 0 and len(c.service.seen) == n, "said twice"
    # Without a model, it waits for one.
    c = case("winit3", settings={"model": "", "services": {n: {"url": "URL", "api": "chat", "key_env": "STAND_KEY"} for n in ("stand", "two")}})
    s = c.home + "/.config/bloodbank/settings.json"; x = open(s).read().replace("URL", c.url + "/v1"); open(s, "w").write(x)
    t = Person(c, "init"); t.wait("Which service?", "stand/..."); t.type("\r"); t.wait("big", gone="Which service?"); assert not [p for p, _ in c.service.seen if "completions" in p]
    t.type("big"); t.wait("› big"); t.type("\r"); t.wait("I wrote it."); t.ready(); t.type(CTRL_D); assert t.end() == 0; t.tidy()

def t_size():
    c = A.Case("wsize", "chat"); p = Person(c); p.ready(); p.say("tools please"); p.wait("GOT", "tokens in"); p.ready()
    for cols, rows in ((60, 20), (24, 8), (12, 4), (200, 50), (80, 24)):
        p.glass.size(cols, rows); fcntl.ioctl(p.fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
        p.wait("Too small") if cols < 24 else p.wait("›", "╰", gone="Too small")
    s = p.wait("BloodBank", "enter send"); assert max(map(len, s.split("\n"))) <= 80, s
    p.type(F1); p.wait("Keys and commands", "/think"); p.type(" "); p.wait(gone="Keys and commands"); p.type(CTRL_D); assert p.end() == 0

def t_killed():
    """However one of the two ends, the other does not stay, and the terminal is as before."""
    c = A.Case("wkilled", "chat")
    p = Person(c); p.ready(); b = p.behind(); os.kill(p.pid, signal.SIGTERM); code = p.end(); assert code in (143, -15), code; p.tidy(); assert gone(b)
    p = Person(c); p.ready(); p.say("sleep please"); p.wait("Running"); time.sleep(0.6); b = p.behind(); os.kill(p.pid, signal.SIGKILL); p.end(); assert gone(b); time.sleep(0.3); assert not left_of(c), left_of(c)
    p = Person(c); p.ready(); os.kill(p.behind(), signal.SIGKILL); assert p.end() == 1; p.tidy(); assert "the agent behind the screen ended" in p.text(), p.text()
    # The window of the terminal is closed.
    p = Person(c); p.ready(); b = p.behind(); os.close(p.fd); assert gone(b) and gone(p.pid); os.waitpid(p.pid, 0)

def t_failed():
    """A command that failed says so once."""
    c = A.Case("wfailed", "chat", scripts={"fail": [{"calls": [("shell", json.dumps({"command": "echo so far; exit 3"}))]}, {"text": "It failed."}]})
    p = Person(c); p.ready(); p.say("fail please"); s = p.wait("It failed.", "tokens in"); assert "✗ run  echo so far; exit 3" in s and "│ so far" in s and "[exit 3]" not in s and s.count("exit 3") == 2, s
    p.type(CTRL_D); assert p.end() == 0

def t_trouble():
    p = Person(A.Case("wtrouble", "chat", env={"STAND_KEY": "bad"})); p.ready(); p.say("hello please"); p.wait("Incorrect API key"); p.ready(); p.type(CTRL_D); assert p.end() == 0
    c = A.Case("wnothing", "chat"); os.remove(c.home + "/.config/bloodbank/settings.json"); c.env.pop("STAND_KEY"); c.env["PATH"] = "/usr/bin:/bin"
    p = Person(c); assert p.end() == 2; p.tidy(); assert "bloodbank login" in p.text(), p.text()
    c = A.Case("wdamaged", "chat"); open(c.home + "/.config/bloodbank/settings.json", "w").write("{")
    p = Person(c); assert p.end() == 2; p.tidy(); assert "settings.json" in p.text(), p.text()
    p = Person(A.Case("wfolder", "chat"), "-c"); assert p.end() == 2; p.tidy(); assert "no conversation to go on with" in p.text(), p.text()

def t_nasty():
    """What a model writes steers nothing: the small terminal above refuses what it does not know, and the title stays."""
    evil = "\x1b]0;PWNED\x07\x1b[2J\x1b]52;c;UFdORUQ=\x07\x9b31m \u202eabc\r\nplain end"
    c = A.Case("wnasty", "chat", scripts={"nasty": [{"text": evil, "thought": evil, "calls": [("shell", json.dumps({"command": "printf '\\033]0;PWNED\\007\\033[2Jraw'; echo done", "net": True}))]}, {"text": evil}]})
    p = Person(c); p.ready(); p.say("nasty please"); p.wait("BloodBank asks"); time.sleep(1); p.type("y"); p.wait("tokens in"); p.ready(); p.type("\x0f"); p.wait("plain end"); p.ready()
    assert not any("PWNED" == t for t in p.glass.titles) and not p.glass.clip and "\u202e" not in p.text(), (p.glass.titles, p.glass.clip)
    p.say("/copy"); p.wait("Copied"); end = time.time() + 3
    while time.time() < end and not p.glass.clip: p.read(0.05)
    assert p.glass.clip and p.glass.clip[0].endswith("plain end"), p.glass.clip
    p.type(CTRL_D); assert p.end() == 0; p.tidy()

def t_paste():
    c = A.Case("wpaste", "chat"); p = Person(c); p.ready()
    p.type("\x1b[200~hello one\rtwo\nthree\x1b[201~"); p.wait("› hello one", "  two", "  three"); time.sleep(0.3); assert not c.service.seen
    p.type("\r"); p.wait("Grüße"); p.ready(); assert c.service.seen[-1][1]["messages"][-1]["content"] == "hello one\ntwo\nthree", c.service.seen[-1][1]["messages"][-1]
    p.type("hello\x1b\rmore"); p.wait("› hello", "  more"); p.type(CTRL_C); p.ready(); p.type(CTRL_D); assert p.end() == 0

def t_picture():
    """A screenshot from a real clipboard, and files that are dropped here."""
    x = A.Clipboard()
    if not x.p: print("left out: picture (no Xvfb or xclip here)"); return
    try:
        c = A.Case("wpicture", "chat"); p = Person(c, env=x.env); p.ready()
        x.copy(A.png(), "image/png"); p.type("hello \x16"); p.wait("› hello [Picture 1]"); p.type("there\r"); p.wait("Grüße"); p.ready()
        assert A.sizes(c) == [(60, 40)], A.sizes(c)
        # Enter right after it, and many terminals send an empty paste if there is no text.
        x.copy(A.png(50, 30), "image/png"); p.type("hello \x1b[200~\x1b[201~\r"); p.wait("[Picture 2]", "Grüße", "tokens in"); p.ready()
        end = time.time() + 10
        while len(c.service.seen) < 2 and time.time() < end: p.read(0.05)
        p.ready(); assert A.sizes(c) == [(60, 40), (50, 30)], A.sizes(c)
        f = c.dir + "/my shot.png"; open(f, "wb").write(A.png(20, 10))
        p.type("\x1b[200~'%s'\x1b[201~" % f); p.wait("› [Picture 3]"); p.type("\x7f\x7f"); p.ready()
        p.say("/paste " + f); p.wait("› [Picture 4]"); p.type("\x7f\x7f"); p.ready()
        # A file that is not there stays what it was: text. Text in the clipboard is pasted as text.
        p.type("\x1b[200~/nowhere/a.png\x1b[201~"); p.wait("does not exist", "› /nowhere/a.png"); p.type(CTRL_C); p.ready()
        x.copy("hello Grüße".encode()); p.type("\x16"); p.wait("› hello Grüße"); p.type(CTRL_C); p.ready()
        x.copy(("file://%s\r\n" % f.replace(" ", "%20")).encode(), "text/uri-list"); p.type("\x1bv"); p.wait("› [Picture 5]"); p.type(CTRL_C); p.ready()
        x.copy(b"no picture at all", "image/png"); p.type("\x16"); p.wait("can't read this kind of picture"); p.ready()
        p.type(CTRL_D); assert p.end() == 0; p.tidy()
    finally: x.end()

def t_picture_none():
    c = A.Case("wpicturenone", "chat"); p = Person(c); p.ready()
    p.type("\x16"); p.wait("There is no clipboard here", "/paste FILE"); p.ready()
    p.type(CTRL_D); assert p.end() == 0
    # Another kind of desktop, and a picture that the services do not take as it is.
    import struct
    bmp = b"BM" + struct.pack("<IHHI", 54 + 8 * 4, 0, 0, 54) + struct.pack("<IiiHHIIiiII", 40, 2, 4, 1, 24, 0, 32, 0, 0, 0, 0) + bytes(32)
    p = Person(c, env=A.wayland(c, {"text/html": b"<img>", "image/bmp": bmp})); p.ready()
    p.type("hello \x16"); p.wait("› hello [Picture 1]"); p.type("\r"); p.wait("Grüße"); p.ready(); assert A.sizes(c) == [(2, 4)], A.sizes(c)
    p.type(CTRL_D); assert p.end() == 0

def t_mouse():
    c = A.Case("wmouse", "chat"); p = Person(c); p.ready(); p.say("tools please"); p.wait("GOT", "tokens in"); p.ready()
    def click(text):
        for y, l in enumerate(p.text().split("\n")):
            if text in l: x = sum(2 if unicodedata.east_asian_width(k) in "WF" else 1 for k in l[:l.index(text)]); p.type("\x1b[<0;%d;%dM\x1b[<0;%d;%dm" % (x + 1, y + 1, x + 1, y + 1)); return
        raise AssertionError("nothing to click: " + text)
    click("Thought for"); p.wait("Let me see…"); click("Thought for"); p.wait(gone="Let me see…")
    click("default"); p.wait("How hard should it think?", "low "); click("low "); p.wait("Thinking: low", gone="How hard"); p.ready()
    click("stand/big"); p.wait("Which"); p.type(ESC); p.wait(gone="Which"); p.type(CTRL_D); assert p.end() == 0

def t_plain():
    """Terminals that can do little get the talk line by line."""
    c = A.Case("wplain", "chat"); p = Person(c, env={"TERM": "dumb"}); p.glass.take = lambda m: None
    end = time.time() + 10
    while b"Commands run in a sandbox" not in p.seen and time.time() < end: p.read(0.05)
    assert b"Commands run in a sandbox" in p.seen and b"\x1b[?1049h" not in p.seen; os.write(p.fd, b"\x04"); assert p.end() == 0


def main():
    bad = 0; tests = [(k[2:], v) for k, v in globals().items() if k.startswith("t_") and word in k]
    from concurrent.futures import ThreadPoolExecutor
    def one(x):
        try: x[1](); return None
        except Exception as e: return "WRONG %s: %s" % (x[0], e if isinstance(e, AssertionError) and str(e) else repr(e)) + " (line %d)" % e.__traceback__.tb_next.tb_lineno
    with ThreadPoolExecutor(4) as p:
        for r in p.map(one, tests):
            if r: bad += 1; print(r)
    print("%d tests, %d wrong" % (len(tests), bad)); shutil.rmtree(A.base, ignore_errors=True); sys.stdout.flush(); os._exit(1 if bad else 0)

if __name__ == "__main__": main()
