# What changed

The newest version is at the top. `bloodbank update` gets it, and `bloodbank update 0.1.0` goes back to that one.

## 0.1.2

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
