# What changed

The newest version is at the top. `bloodbank update` gets it, and `bloodbank update 0.1.0` goes back to that one.

## 0.1.5

- Websites: blood cells can build a site that was built before. Until now that stopped with "Invalid cross-device link".
- Websites: on a page that reads from right to left, the buttons at the top stand under the text, also if their words are
  English.

## 0.1.4

- `bloodbank login nanogpt` also says where to open an account, if you have no key yet. It is a referral link of BloodBank's author,
  and it says so. The page for the key is the same as before.

## 0.1.3

- **Websites.** [bloodpress](https://github.com/ngmisl/bloodpress) is inside now. `bloodbank add bloodpress` puts a small website
  from Markdown into your project, and then you tell the agent what it should become. It has a guide for that, which it reads
  when a task is about a website. The address, the texts and the colours are yours to fill in, and nothing that is there already
  is changed.
- `bloodbank add bloodpress --pages` also writes a workflow that builds the site and publishes it on GitHub Pages with every
  push. It needs one setting on GitHub before the first push, and the command says which.
- `bloodbank bloodpress build website` and its other commands are there for you too, without the agent.

## 0.1.2

- **With internet allowed, commands could reach other programs on this computer, and the home network.** Now they can't: public
  addresses work, and nothing else does. Every command has a network of its own, and with internet the only way out of it is a
  small proxy, which BloodBank runs for that command and which looks at every address first. Most tools need nothing for this.
  What doesn't know proxies, `ssh`, and everything over UDP has no internet any more, and the agent is told why. To try a server, the agent
  has to start it in the same command. The README says more, under "With internet".
- Commands could also reach a program that waits at a Unix socket in the project folder, even without internet. They can't any more, if
  the kernel knows that rule (Landlock 9). Folders that you open in the settings, under `sandbox`, are open for this too.
- A file that was open in the program that started BloodBank stayed open for commands, and they could read it. Now they get only
  input, output and errors.
- If this computer needs a proxy itself, commands don't see its address and password any more. Only proxies that start with `http://` work.
- `bloodbank doctor` said that the sandbox doesn't work if `PATH` names a folder like `~/go/bin`. That was wrong. It looks more closely now:
  whether commands see anything else of the home folder, and whether they reach a program on this computer, without and with internet.
- On the full screen, the number at the bottom right that says how full the model's window is moves after every step, and
  when room is made. Until now, it stood still until the whole answer was done, and that can take many minutes.

## 0.1.1

Found in the first test with a real model, started by another agent:

- `bloodbank run` and `init` hung without a word when their input was left open, as agents and scripts often do. Now a task
  starts without it after 3 seconds and says so. `bloodbank run - "TASK"` waits for input that takes long.
- A service that stops answering no longer makes BloodBank wait for ever. After 5 minutes of silence it asks once more, and
  then gives up with the reason. `bloodbank set patience` changes that.
- An answer that is complete counts at once, even if the service never closes the line.
- For programs that read along: which model is asked, and a sign of life at least every minute.
- NanoGPT is asked at the address that its documentation recommends for programs, which also takes larger pictures.

## 0.1.0

The first release. Until now, BloodBank had to be built from its source.

- Ready-made for Linux on x86-64 and ARM, in one file that brings its own C library, so it runs on old and new systems.
- `bloodbank update` gets the newest version, `bloodbank version` says which one you have, and `bloodbank doctor` says
  when there is a newer one.
- Everything that the README describes: plans and keys, the sandbox, the screen, blood cells, the memory, decision models.
