"""Talks with the agent behind the full screen, over the pipes that the screen uses, against the stand-in service.

    python3 -I tests/behind.py BLOODBANK [WORD IN A TEST'S NAME]
"""
import json, os, signal, subprocess, sys, time, select
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import agent as A

word = sys.argv[2] if len(sys.argv) > 2 else ""


class Behind:
    def __init__(self, case, *args, env={}, program=None):
        self.case, self.all, self.rest = case, [], b""
        self.p = subprocess.Popen([program or A.bank, "behind", *args], cwd=case.project, env={**case.env, **env}, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def say(self, wish, /, **more):
        self.p.stdin.write((json.dumps({wish: more} if more else wish) + "\n").encode()); self.p.stdin.flush()

    def until(self, *names, seconds=15):
        """All that is told until one of these comes."""
        end, got = time.time() + seconds, []
        while time.time() < end:
            while b"\n" in self.rest:
                l, self.rest = self.rest.split(b"\n", 1)
                m = json.loads(l); kind, what = (m, {}) if type(m) is str else next(iter(m.items()))
                got.append((kind, what)); self.all.append((kind, what))
                if kind in names: return got
            if not select.select([self.p.stdout], [], [], 0.2)[0]: continue
            b = os.read(self.p.stdout.fileno(), 65536)
            if not b: break
            self.rest += b
        raise AssertionError("never came: %s. What came: %s. %s" % (names, got[-20:], self.p.stderr.read()[-800:] if self.p.poll() is not None else ""))

    def end(self, seconds=8):
        self.p.stdin.close(); return self.p.wait(seconds)


def of(got, kind): return [w for k, w in got if k == kind]
def text(got, kind="Text"): return "".join(w["text"] for w in of(got, kind))

def t_talk():
    c = A.Case("btalk", "chat"); b = Behind(c)
    got = b.until("Ready"); o = of(got, "Open")[0]
    assert o["model"] == "stand/big" and o["project"].endswith("project") and not o.get("on"), o
    b.say("Say", text="tools please"); got = b.until("Ready")
    assert "Let me see" in text(got, "Thought") and "I write a file." in text(got), got
    calls, results = of(got, "Call"), of(got, "Result")
    assert [x["name"] for x in calls] == ["write", "shell"] and json.loads(calls[1]["args"])["command"].startswith("wc"), calls
    assert len(results) == 2 and "2 a.txt" in results[1]["text"] and not results[1].get("bad"), results
    s = of(got, "Sums")[0]; assert s["input"] > 0 and s["window"] == 200000, s
    assert b.end() == 0
    # Going on shows what was said.
    b = Behind(c, "-c"); got = b.until("Ready")
    assert of(got, "Open")[0]["on"] and [x["who"] for x in of(got, "Past")] == ["user", "assistant", "tools", "assistant"], got
    assert of(got, "Before")[0]["texts"] == ["tools please"]
    b.say("New"); got = b.until("Ready"); assert not of(got, "Open")[0].get("on"), got
    b.say("Talks"); got = b.until("Ready"); all = of(got, "Talks")[0]["all"]
    assert len(all) == 1 and "tools please" in all[0]["about"], all
    b.say("Resume", file=all[0]["name"]); got = b.until("Ready"); assert of(got, "Open")[0]["on"] and len(of(got, "Past")) == 4, got
    assert b.end() == 0

def t_picture():
    """A picture stays in the conversation, comes back with it, and goes along when another agent takes over."""
    c = A.Case("bpicture", "chat"); f = c.dir + "/shot.png"; open(f, "wb").write(A.png())
    r = subprocess.run([A.bank, "picture", f, c.dir + "/none.png"], cwd=c.project, env=c.env, capture_output=True, text=True, timeout=20)
    s = json.loads(r.stdout); assert s["text"] == "[Picture 1]" and "none.png does not exist" in s["why"], s
    b = Behind(c); b.until("Ready"); b.say("Say", text="hello [Picture 1] and [Picture 9]"); b.until("Ready"); assert A.sizes(c) == [(60, 40)], A.sizes(c)
    assert b.end() == 0
    b = Behind(c, "-c"); got = b.until("Ready"); assert of(got, "Before")[0]["texts"] == ["hello [Picture 1] and [Picture 9]"], got
    b.say("Say", text="hello again"); b.until("Ready"); assert A.sizes(c) == [(60, 40)], A.sizes(c)
    b.say("Handover"); got = b.until("Ready"); assert of(got, "Cleaned"), got
    b.say("Say", text="hello"); b.until("Ready"); assert "You take over" in json.dumps(c.service.seen[-1][1]), c.service.seen[-1][1]
    assert b.end() == 0

def t_think():
    c = A.Case("bthink", "chat"); b = Behind(c); b.until("Ready")
    b.say("Levels"); l = of(b.until("Ready"), "Levels")[0]
    assert [x["name"] for x in l["all"]] == ["low", "medium", "high"] and l["usual"] == "medium" and l["known"], l
    b.say("Think", level="high"); b.until("Ready"); b.say("Say", text="hello please"); b.until("Ready")
    assert c.service.seen[-1][1]["reasoning_effort"] == "high"
    b.say("Think", level="low", keep=True); b.until("Ready")
    assert json.load(open(c.home + "/.config/bloodbank/settings.json"))["effort"] == "low"
    b.say("Think", level=""); b.until("Ready"); b.say("Say", text="hello please"); b.until("Ready")
    assert "reasoning_effort" not in c.service.seen[-1][1]
    assert b.end() == 0

def planned(c, b):
    """A plan waits for the user's yes, and until then nothing in the project can change."""
    f = c.project + "/still.txt"
    def says(text, **k):
        A.decides(c, **k); b.say("Say", text=text); got = b.until("Ready", seconds=60); return text_of(got)
    def text_of(got): return text(got), " ".join(w["text"] for w in of(got, "Note")), A.j(of(got, "Result"))
    said, notes, _ = says("still please", plan=0.9); assert "read-only" in said and "until you agree" in notes, (said, notes)
    assert not os.path.exists(f) and "wants to see it first" in json.dumps(c.service.seen[-1][1])
    q = c.service.asked[-1]["questions"]; assert "plan" in q and "begin" not in q, q
    # An objection is no yes, and a yes is no small talk.
    said, notes, _ = says("still no, use another name", plan=0.9, begin=0.2, simple=0.99, needs=0.0); assert "read-only" in said and "goes on with the plan" in notes and not os.path.exists(f), (said, notes)
    q = c.service.asked[-1]["questions"]; assert "begin" in q and "plan" not in q, q
    said, notes, _ = says("still yes", begin=0.9, simple=0.99, needs=0.0); assert "new: still.txt" in said and open(f).read() == "changed\n", (said, notes)
    assert "you can change files again" in json.dumps(c.service.seen[-1][1]); os.remove(f)
    # What is simple begins right away.
    said, notes, _ = says("still please", plan=0.2); assert os.path.exists(f) and "plan" not in notes, (said, notes)

def t_plan():
    c = A.Case("bplan", "chat", {"plan": "ask"}); A.decides(c); b = Behind(c); b.until("Ready"); planned(c, b); assert b.end() == 0

def t_cells():
    """Before the user agrees to a plan, only white cells can work, and they change nothing. Then red ones may too."""
    c = A.Case("bcells", "chat", {"plan": "ask"}); S = c.service.scripts; A.git(c)
    S.update({"swarm": A.swarm(A.red("one"), A.red("two")), "look": A.swarm(A.white("eyes"), A.white("more")), "eyes": A.sh("echo x > eyes.txt; echo x > .git/HEAD; ls -A"), "more": A.sh("echo fine"), "one": A.sh("echo 1 > one.txt"), "two": A.sh("echo 2 > two.txt")})
    b = Behind(c); b.until("Ready"); A.decides(c, plan=0.9)
    b.say("Say", text="swarm please"); got = b.until("Ready"); assert "Until then, only white cells can work" in of(got, "Result")[0]["text"], got
    A.decides(c, begin=0.1); b.say("Say", text="look first"); got = b.until("Ready", seconds=40); said = of(got, "Result")[0]["text"]
    assert said.count("Read-only file system") == 2 and "## more (white): done" in said and A.files(c, "eyes.txt") == [None], said
    A.decides(c, begin=0.9); b.say("Say", text="swarm now"); got = b.until("Ready", seconds=40)
    assert A.files(c, "one.txt", "two.txt") == ["1\n", "2\n"], got
    rows = of(got, "Cells"); assert rows and [x["state"] for x in rows[-1]["all"]] == ["done", "done"] and any(x["state"] == "works" for r in rows for x in r["all"]), rows
    assert sum(len(of(got, k)) for k in ("Call", "Result")) == 2, got
    assert b.end() == 0

def t_full():
    """After every step it says how full the window is. What the cells have in theirs is not meant."""
    c = A.Case("bfull", "chat"); cell = [{"calls": [("shell", A.j({"command": "echo x"}))], "used": 150000}, {"text": "done", "used": 155000}]
    c.service.scripts.update({"swarm": [{**A.swarm(A.red("one"), A.red("two"))[0], "used": 20000}, {"text": "fine", "used": 30000}], "one": cell, "two": cell})
    b = Behind(c); b.until("Ready"); b.say("Say", text="swarm please"); got = b.until("Ready", seconds=40); f = of(got, "Full"); used = [x["used"] for x in f]
    assert "## two (red): done" in of(got, "Result")[0]["text"], got
    assert {x["window"] for x in f} == {200000} and used[0] < 1000 and used[1] == 20010 and 20010 < used[2] < 25000 and used[3:] == [30010] and of(got, "Sums")[0]["used"] == 30010, f
    assert b.end() == 0

def t_update():
    """Another version came while the talk was open: it says so, and sends nothing."""
    c = A.Case("bupdate", "chat"); me = A.made(c, "0.1.0", to=c.home + "/bloodbank"); b = Behind(c, program=me); b.until("Ready"); b.say("Say", text="hello please"); b.until("Ready"); n = len(c.service.seen)
    os.replace(A.made(c, "0.2.0"), me); b.say("Say", text="again please"); got = b.until("Ready")
    assert "BloodBank was updated while this conversation was open" in json.dumps(got) and len(c.service.seen) == n, got
    assert b.end() == 0

def t_ask():
    c = A.Case("bask", "chat"); b = Behind(c); b.until("Ready")
    b.say("Say", text="net please"); a = of(b.until("Ask"), "Ask")[0]; assert a["rule"] == "net" and "echo out" in a["what"], a
    b.say("Answer", word="no"); got = b.until("Ready"); assert "did not allow" in of(got, "Result")[0]["text"], got
    b.say("Say", text="net please"); b.until("Ask"); b.say("Answer", word="always"); got = b.until("Ready"); assert "out" in of(got, "Result")[0]["text"], got
    b.say("Say", text="net please"); got = b.until("Ready"); assert not of(got, "Ask"), got
    # The screen goes away with a question open: no.
    b2 = Behind(A.Case("bask2", "chat")); b2.until("Ready"); b2.say("Say", text="net please"); b2.until("Ask")
    b2.p.stdin.close(); got = b2.until("Ready"); assert "did not allow" in of(got, "Result")[0]["text"], got
    assert b2.p.wait(8) == 0 and b.end() == 0

def t_stop():
    c = A.Case("bstop", "chat"); b = Behind(c); b.until("Ready")
    b.p.send_signal(signal.SIGINT)  # too late or too early: nothing runs
    b.say("Say", text="slow please"); b.until("Text"); b.p.send_signal(signal.SIGINT); t = time.time(); got = b.until("Ready")
    assert time.time() - t < 3 and "Stopped" in of(got, "Note")[-1]["text"], got
    b.say("Say", text="sleep please"); b.until("Call"); time.sleep(0.8); b.p.send_signal(signal.SIGINT); got = b.until("Ready")
    assert "stopped by the user" in json.dumps(got), got
    b.say("Say", text="hello please"); assert "Grüße" in text(b.until("Ready"))
    # Asked to end while it works, it ends, and so does what it started.
    b.say("Say", text="sleep please"); b.until("Call"); time.sleep(0.8); b.p.terminate(); b.until("Result", "Note"); assert b.p.wait(8) == 143
    time.sleep(0.3); left = subprocess.run(["pgrep", "-f", c.project], capture_output=True, text=True).stdout.split()
    assert not left, left

def t_model():
    c = A.Case("bmodel", "chat"); b = Behind(c); b.until("Ready")
    b.say("Models"); m = of(b.until("Ready"), "Models")[0]; assert "stand/..." in [x["name"] for x in m["all"]], m
    b.say("Models", service="stand"); m = of(b.until("Ready"), "Models")[0]; assert [x["name"] for x in m["all"]] == ["stand/small", "stand/big", "stand/mute"] and "The big one" in m["all"][1]["about"], m
    b.say("Models", service="nowhere"); m = of(b.until("Ready"), "Models")[0]; assert not m["all"] and m["why"], m
    b.say("Say", text="hello please"); b.until("Ready")
    b.say("Model", name="stand/mute"); got = b.until("Ready"); assert not of(got, "Open") and of(got, "Levels")[0]["model"] == "stand/mute", got
    b.say("Say", text="again please"); assert "second answer" in text(b.until("Ready"))
    b.say("Model", name="stand/small", keep=True); b.until("Ready"); assert json.load(open(c.home + "/.config/bloodbank/settings.json"))["model"] == "stand/small"
    b.say("Model", name="nowhere/x"); got = b.until("Ready"); assert of(got, "Note"), got
    assert b.end() == 0
    # Nobody chose a model yet, but there are some.
    c = A.Case("bfirst", "chat", {"model": ""}); b = Behind(c); got = b.until("Ready")
    assert of(got, "Open")[0]["model"] == "" and of(got, "Models")[0]["all"], got
    b.say("Say", text="hello please"); assert "Choose a model" in of(b.until("Ready"), "Note")[0]["text"]
    b.say("Model", name="stand/big", keep=True); assert of(b.until("Ready"), "Open")[0]["model"] == "stand/big"
    b.say("Say", text="hello please"); assert "Grüße" in text(b.until("Ready")); assert b.end() == 0

def t_memory():
    c = A.Case("bmemory", "chat"); b = Behind(c); b.until("Ready")
    b.say("Memory"); got = b.until("Ready"); assert of(got, "Memory")[0]["all"] == [], got
    b.say("Remember", words="/remember We ship on Fridays"); got = b.until("Ready"); m = of(got, "Memory")[0]; assert m["said"].startswith("Remembered as #1") and m["all"][0]["name"] == "#1" and m["all"][0]["about"] == "We ship on Fridays" and m["all"][0]["value"].endswith("by you"), got
    b.say("Remember", words="/forget 9"); got = b.until("Ready"); assert "there is no note 9" in of(got, "Memory")[0]["said"] and len(of(got, "Memory")[0]["all"]) == 1, got
    b.say("Remember", words="/forget #1"); got = b.until("Ready"); assert of(got, "Memory")[0]["all"] == [], got
    assert b.end() == 0

def t_room():
    c = A.Case("broom", "messages").set(window=40000, output=10000, context=50); c.service.shakes = 2; b = Behind(c); b.until("Ready")
    b.say("Settings"); s = of(b.until("Ready"), "Settings")[0]; x = {y["name"]: y for y in s["all"]}
    assert x["context"]["value"] == "50" and x["context"]["kind"] == "number" and x["model"]["value"] == "stand/big" and [y["name"] for y in x["memory"]["all"]] == ["on", "off"], s
    def after(got):
        """What it says about the window right after it was cleaned, in percent."""
        i = max(i for i, (k, _) in enumerate(got) if k == "Cleaned"); return (of(got[i:], "Full")[0]["used"] * 100 + 20000) // 40000
    b.say("Say", text="grow please"); got = b.until("Ready", seconds=30); w = of(got, "Cleaned"); assert len(w) == 1 and w[0]["way"] == "Shake" and w[0]["after"] < 34 < 50 <= w[0]["before"], w
    assert after(got) == w[0]["after"], (after(got), w)
    b.say("Handover"); got = b.until("Ready"); w = of(got, "Cleaned"); assert len(w) == 2 and not w[0].get("text") and "- [ ] run the tests" in w[1]["text"] and w[1]["after"] < w[1]["before"], w
    assert of(got, "Sums")[0]["used"] < 15000, got[-3:]
    b.say("Set", name="context", value="off"); got = b.until("Ready"); assert of(got, "Settings")[0]["said"] == "context: off", got
    b.say("Set", name="context", value="lots"); got = b.until("Ready"); assert "20 to 80 %" in of(got, "Note")[0]["text"], got
    b.say("Say", text="chatter please"); got = b.until("Ready", seconds=40); w = of(got, "Cleaned"); assert w and w[-1]["before"] >= 80 and after(got) == w[-1]["after"] < 50, (after(got), w)
    # The list shows each conversation once, by how it began.
    b.say("Talks"); t = of(b.until("Ready"), "Talks")[0]["all"]; assert len(t) == 1 and "grow please" in t[0]["about"], t
    b.say("Resume", file=t[0]["name"]); got = b.until("Ready"); assert [p["who"] for p in of(got, "Past")][0] == "handover", got
    # A handover that is stopped changes nothing.
    c.service.scripts["Write"] = [{"text": "slowly " * 200, "slow": 0.2, "piece": 20}]
    b.say("Handover"); b.until("Cleaned"); time.sleep(0.5); b.p.send_signal(signal.SIGINT); got = b.until("Ready"); assert "stays as it was" in of(got, "Note")[0]["text"], got
    assert b.end() == 0


if __name__ == "__main__":
    bad = 0; all = [(n, f) for n, f in list(globals().items()) if n.startswith("t_") and word in n]
    for n, f in all:
        try: f(); print("ok   ", n[2:])
        except AssertionError as e: bad += 1; print("WRONG", n[2:], str(e)[:3000])
    print("%d tests, %d wrong" % (len(all), bad)); sys.exit(bad > 0)
