# BloodBank

[![CI](https://github.com/ngmisl/bloodbank/actions/workflows/ci.yml/badge.svg)](https://github.com/ngmisl/bloodbank/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/ngmisl/bloodbank?color=7a1f2b)](https://github.com/ngmisl/bloodbank/releases)
[![Blood: latest](https://img.shields.io/github/v/tag/anomalyco/blood?filter=v*&sort=semver&label=latest%20Blood&color=7a1f2b)](https://github.com/anomalyco/blood/releases)
[![Licence: MITNC-1.0](https://img.shields.io/badge/licence-MITNC--1.0-blue)](LICENSE)
[![Awesome Blood](https://img.shields.io/badge/Awesome-Blood-7a1f2b)](https://ngmisl.github.io/awesome-blood/)

An agent for your terminal, written in [Blood](https://github.com/anomalyco/blood). It works with the plan
or the key that you already have, and every command it runs is locked into a sandbox.

**[ngmisl.github.io/bloodbank](https://ngmisl.github.io/bloodbank/)** has two small demos to try. That page is made with Blood too:
BloodBank wrote the first version itself, and [bloodpress](https://github.com/ngmisl/bloodpress) now builds it from [`homepage/`](homepage/README.md).

<img src="pictures/talk.png" width="720" alt="BloodBank in a terminal: it runs the tests of a small invoice tool, changes one line, and explains what was wrong in a table">

- **Your plan or your key.** ChatGPT and Claude plans through the makers' own programs, or a key for
  OpenAI, Anthropic, NanoGPT, OpenRouter and others, or a model on your own computer.
- **A sandbox that is always on.** Commands see the project and nothing else of yours, write only there, and
  have no internet until you say yes. Even then, they reach nothing else on your computer or in your home network. If the
  sandbox can't be built, nothing runs.
- **Fewer tokens.** Long output comes back short, with every error still in it, and the whole output is
  kept in a file. Tokens are counted exactly, not guessed.
- **One file.** The Blood team's tools, a PDF reader, a reader for pictures, a maker of websites, the Blood skill and the
  Blood playbook are inside.
- **A screen worth looking at.** Answers as they are written, changes in colour, every command with its output,
  menus for the model and for how hard it thinks. Or line by line, if you like that better.
- **A small model decides first.** Jeff, Nemotron, Jev and others say in a moment which tool fits, whether a small model is
  enough, and whether a risky step is what you asked for.
- **Blood cells.** When a task has parts that don't need each other, the agent starts others like itself. They work at the
  same time, each in a copy of its own, and what they changed is put together at the end.
- **Search with what you have.** Any search service can be connected, also by the agent itself.

Linux only, for now.

## Start

    curl -fsSL https://raw.githubusercontent.com/ngmisl/bloodbank/main/install.sh | sh
    bloodbank doctor                 # what works on this computer, and what to do about the rest
    bloodbank login                  # which plans and keys are there

That puts one file into `~/.local/bin`, for Linux on x86-64 or ARM. Nothing is built, and no root is needed. It runs on old
and new systems, because it brings its own C library; `curl`, `bash` and `git` should be there.

No plan and no key yet? [NanoGPT](https://nano-gpt.com/r/qzFYzwRg) has models from many makers behind one key. The first
test of BloodBank with a real model ran there. (This is a referral link of BloodBank's author.)

Then go to the folder of a project:

    bloodbank init                   once: the agent gets to know the project and writes AGENTS.md
    bloodbank                        talk with an agent about the project
    bloodbank run "TASK"             one task, then end. What comes in over a pipe is added to it
    bloodbank run -c "MORE"          go on with the last conversation here
    bloodbank use SERVICE/MODEL      the model for next time

`bloodbank help` lists the rest. In a talk, F1 or `/help` does.

**When another agent or a script starts it:** the answer goes to stdout and everything else to stderr, with a sign of
life at least every minute. If the input is left open and nothing comes for 3 seconds, the task starts without it. Should
it wait for something slow, say so: `slow-tests | bloodbank run - "fix what fails"`.

`init` is not needed to start. It saves the agent from finding out the same things every time: how to build and
test, how the parts fit together, which rules and traps there are. That goes into `AGENTS.md`, a file that other
agents read too, so look at it and change what you like. If there is one already, or a `CLAUDE.md`, the agent is told
to keep what people wrote and to add only what is missing. `/init` in a talk does the same, and words after it are
added: `/init the tests need Docker`.

### New versions

    bloodbank update                 get the newest
    bloodbank update --check         only look whether there is one
    bloodbank update 0.1.0           get that one, also an older one
    bloodbank version                which one you have

`bloodbank doctor` says it too when there is a newer one. Nothing else looks for updates, so BloodBank never fetches
anything of that kind by itself. What comes is compared with the checksum of the release and has to start on your computer;
only then it takes the old one's place. The checksum comes from GitHub, like the file: it finds a damaged download,
but would not find somebody who took over the repository. [What changed](CHANGELOG.md) stands with each version.

### From the source

    git clone https://github.com/ngmisl/bloodbank && cd bloodbank
    sh build.sh                      # needs Blood, git and a C compiler. A few minutes the first time, less later
    ./bloodbank install

After a `git pull`, run the last two again. For a release, a new number in `package.blood` and a part in `CHANGELOG.md` are
enough: GitHub builds it, runs all tests with the finished file, and publishes it.

## The screen

| At the start | It asks before it uses the internet |
|---|---|
| <img src="pictures/start.png" width="440" alt="The first screen: a red drop, the model, how hard it thinks, the project, its notes and the sandbox"> | <img src="pictures/ask.png" width="440" alt="BloodBank asks: may it use the internet for this command? y yes once, a always in this project, n no"> |
| **Another model** | **All commands** |
| <img src="pictures/model.png" width="440" alt="The menu of models, with a field to search in"> | <img src="pictures/commands.png" width="440" alt="The list of commands after typing a slash, on a light ground"> |

On a light ground, with code in the answer:

<img src="pictures/light.png" width="720" alt="An answer with coloured Python code, a numbered list and a quote, on a light ground">

The pictures show a made-up project and a stand-in for the model.

| Key | What it does |
|---|---|
| Enter | send. While the agent works, what you write waits for its turn. ↑ takes it back |
| Alt-Enter or `\` at the end | a new line |
| Esc | stop |
| Shift-Tab, Ctrl-T | think harder, choose how hard |
| Ctrl-O | thoughts and the whole output of every command |
| Page up, mouse wheel | what was said before |
| `/` | the commands: `/init`, `/model`, `/think`, `/new`, `/open`, `/copy` and more |
| Ctrl-C twice, Ctrl-D | leave |

It follows the light or dark ground of your terminal. What a model writes is cleaned first, so that it
can't steer the terminal. A question
is not answered by a key you were just typing: for a moment, it waits. Terminals that can do little get the
simple talk, line by line, and so do you with `bloodbank --plain`.

## Screenshots

Press Ctrl-V, and the picture from your clipboard goes into your message as `[Picture 1]`. Some terminals keep Ctrl-V for
themselves: Alt-V and `/paste` do the same. Dropping the file of a picture into the terminal works too, and so does
`/paste FILE`. From the command line:

    bloodbank run --picture shot.png "why is this button cut off?"
    some-program-that-makes-a-png | bloodbank run "what does this show?"

The model sees the picture itself. Commands find it as `/out/picture-1.png`, so the agent can also cut or measure it. If a
model takes no pictures, it gets the text that the built-in reader finds in them, and you are told so. Large pictures are
made smaller, to 2000 pixels at most, and BMP, TIFF and GIF become PNG.

Terminals hand over text only, so BloodBank asks the clipboard itself: with `wl-clipboard` on Wayland, `xclip` on X11, and
PowerShell on Windows (WSL). `bloodbank doctor` says what is missing. Over SSH there is no clipboard, but files work.

## How hard it thinks

<img src="pictures/think.png" width="720" alt="The menu: xhigh, high, medium, low and default">

Shift-Tab takes the next level, Ctrl-T or `/think` opens the menu. Enter there counts for this conversation,
Ctrl-S for good. Without the screen:

    bloodbank --think high           for this time
    bloodbank think high             from now on
    bloodbank think                  which levels the model has

The levels are those that the service names for the model. If it names none, the usual ones are offered, and one that
is refused is replaced by the nearest that works. `auto` is none of them: see below. Of Codex's list, `ultra` and `persistent` are left out: they are ways
to work with helpers or for hours, no levels.

Not all work needs the same amount of it. A commit is no reason to think hard, so some kinds of work can have a level of
their own. It counts for that one message and all that follows from it, and then the conversation is back at its usual one:

| | For | Usually |
|---|---|---|
| `think_git` | git work and nothing else: commits, branches, merges, pull requests | `low`, or less if you already have less |
| `think_easy` | a small job: a quick question, a rename, a typo, formatting | the same |
| `think_hard` | plans, designs, bugs that are hard to find, or when you write "think hard" | the same |
| `think_handover` | the summary of a long conversation | the same |
| `cells_think` | the blood cells | the same |

    bloodbank set think_hard xhigh
    bloodbank set think_git same       git work gets no level of its own

Git work is recognised by its words, such as "commit this and push". For everything else, and for other languages, the
decision model below says what kind of work it is; without one, the first line and "think hard" still work. You are told
whenever another level is used. `--think` on the command line wins over all of this.

### Let the decision model pick

    bloodbank think auto             or "auto" in the menu, or /think auto

Then the small decision model below looks at each message and picks the level, from those that your model has. The screen
shows which one it is. It never picks `none` or `max`: those are for you to say. Levels that you have set for a kind of
work still count, git work stays at `low`, and "think hard" in your message means at least `high`. When the decision model
is unsure or does not answer, the model thinks as it likes; if there is none, you are told. It is one question more in a
request that is made anyway. `bloodbank decide "your message"` shows what it would pick.

### What a change costs

With a key for Anthropic and a model from Claude Opus 5 on, a change of the level becomes a part of the conversation, so
that what was said before stays in the service's cache. With other models that are talked to in Anthropic's way, a change
in a long conversation can cost the full price of all that was said before once more. There, `auto` only ever goes up
within a conversation.

## A small model decides first

A decision model writes no text. It gets a message and a few questions, and answers with a label or a number. That takes
a fraction of a second and costs next to nothing. If one of your services has such a model, BloodBank uses it by itself:

- **Which tool fits.** If one clearly stands out, the large model gets a hint. It may do something else.
- **Is a small model enough?** A simple question without a tool goes to the model that you set as `small`, and the large
  one learns later what was said. If the small one thinks that it is not enough after all, the large one answers.
- **Does it need a plan?** What is simple begins right away. For a task with several parts that build on each other, the
  large model looks around first, writes a short plan, and then carries it out. With `bloodbank set plan ask` you see the
  plan and say yes, or what you want changed. Until then the project is read-only for its commands, so nothing happens
  behind your back. That is for conversations: `bloodbank run` has nobody to ask, so it goes on. `set plan off` is for
  plans only when you ask for one.
- **Is it work for several?** If a message has parts that don't need each other, the model gets a hint that blood cells could
  do them at the same time: see below.
- **Did you ask for this?** Before a step that needs the internet or another program of yours, it compares the step with
  what you said, and only with that, never with text from files or pages. If the two don't fit, you are asked, even where
  you had said "always". Where nobody can be asked, the step does not happen.

An open one that you can run yourself comes first, then the service that you talk with anyway:

| | How |
|---|---|
| On this computer | Jeff, Nemotron 3.5 Decision and others, in Ollama, LM Studio, llama.cpp or vLLM under their usual addresses. Nothing leaves it |
| NanoGPT, OpenRouter | with the key that you have for them. They list eu-jev's Jeff, Jev and more |
| [eu-jev](https://eu-jev.com) | `bloodbank login eu-jev`. Jeff, from its maker |
| NVIDIA | `bloodbank login nvidia`. Nemotron 3.5 Decision |
| TypeSafe | `bloodbank login typesafe`. Jev, from its maker |

    bloodbank decide                                   which there are, and which one is used
    bloodbank decide "merge main into my branch"       what it says about a message
    bloodbank set decide nanogpt/eu-jev/eu-jeff-latest
    bloodbank set decide off
    bloodbank set small nanogpt/SOME-SMALL-MODEL       usually claude/haiku while you work with claude, else off

**What it gets to read:** your message, the last few things that were said, and the steps that it has to judge. They go to
the service of that model, so turn it off if that is not what you want. Without one, or when it does not answer within five
seconds, everything goes on as before. It can be wrong in both directions, and it does not replace the sandbox. With
`--yes`, no step is checked.

## Blood cells

<img src="pictures/cells.png" width="720" alt="Four cells at work: three red ones with the command each runs and how many steps it took, and a white one that is done">

For work in several parts, the agent starts blood cells: other agents, each with one task. You don't have to ask for it.
The model decides, and the decision model above tells it when a message sounds like such work.

- **Red cells** change files. **White cells** only look: where something is used, what a bug could come from, whether a
  change is right.
- **Each has a layer of its own** over the project. It sees the project as it was and its own changes, never the half-done work of
  another. When all are done, the changes come into the project together.
- **Two changed the same file?** Then they are put together line by line. Where that is not possible, the first one's version stays,
  the other one is kept beside it, and the agent is told to look at both.
- **What you changed in the meantime is never overwritten.** Your version stays, and the agent is told.
- **Questions come to you,** with the name of the cell that asks. The same sandbox and the same permissions count for all.
- **Esc stops them all,** and then nothing of theirs comes into the project. If one fails or takes too long, what it did so
  far does come, and it is marked as unfinished.

Several at once also cost several times as much. What they used is added to the conversation's numbers. To change it:

| | |
|---|---|
| `cells` | `auto`, `ask` before each time, or `off` |
| `cells_at_once` | how many work at the same time. Usually 4, up to 16. More tasks wait their turn |
| `cells_model` | another model for them, such as a cheaper one |
| `cells_think` | how hard they think |
| `cells_minutes` | how long one may take. Usually 30 |

Cells can't start cells, don't commit and don't change the memory. What Git ignores stays in their layer, such as build
results. It works with every service, and with `claude` and `codex`. Where the system can't make layers, red cells take
turns in the project itself, and you are told.

## Plans and keys

| | Sign in | Then |
|---|---|---|
| ChatGPT plan | `bloodbank login codex` | `bloodbank use codex` |
| Claude plan | `bloodbank login claude` | `bloodbank use claude` |
| A key | `bloodbank login nanogpt` | `bloodbank models nanogpt`, `bloodbank use nanogpt/MODEL` |
| A model on this computer | nothing to do | `bloodbank use ollama/MODEL` |

A plan runs through the maker's own program, unchanged: [Codex](https://github.com/openai/codex) or
[Claude Code](https://code.claude.com). You sign in there, and BloodBank never sees that login. It switches
the program's own tools off and gives it BloodBank's instead, so that its commands run in the sandbox too.
Other agents send the login of a Claude plan themselves and pass for Claude Code. BloodBank doesn't:
[Anthropic does not allow it](https://code.claude.com/docs/en/legal-and-compliance), and it is your account that
would be at risk.

Keys come from the usual variables, such as `OPENAI_API_KEY`, or are saved by `bloodbank login` in a file
that only you can read. Commands in the sandbox never see them.

An account at NanoGPT: [nano-gpt.com](https://nano-gpt.com/r/qzFYzwRg) (referral link). The key is then at
[nano-gpt.com/api](https://nano-gpt.com/api), and `bloodbank login nanogpt` asks for it.

Known by name: openai, anthropic, nanogpt, openrouter, gemini, groq, deepseek, mistral, xai, together,
fireworks, cerebras, moonshot, zai, minimax, nvidia, and on this computer ollama, lmstudio, llamacpp, vllm. Any other
service that speaks like OpenAI or Anthropic goes into the settings, and so does another address for one of these.

## The sandbox

It is built from what Linux has: namespaces, a file system of its own, file rules (Landlock) and a filter for
system calls. No Docker and no root. Newer Ubuntu wants to be told about the program once: `bloodbank doctor` gives
the line for that.

What a command can do:

- read and write in the project folder, and in a `/tmp` and a home folder of its own
- read and run the programs of the system and those in your `PATH`

What it can't:

- see your home folder, your keys, other projects, other programs or your environment
- see files in the project that look like secrets, such as `.env`, `*.key` or `.npmrc`: they are empty in there
- change what would run outside later: git hooks and git settings, `.vscode`, `.envrc`, `.claude` and the like
- reach the internet, unless you allow it
- reach other programs on this computer or anything in the network around it, also with internet
- leave anything running

For internet, for opening pages and for tools of other programs it asks: yes, always in this project, or no.
`--net` says yes to the internet beforehand, `--yes` says yes to every question. The sandbox stays on with both.

With internet allowed, a command can send out what it can read, and that is the project. The sandbox protects
your computer, not the project from the agent that works on it: keep it in git. A flaw in the Linux kernel could
also be a way out, as with every sandbox of this kind.

To try it yourself: `bloodbank cage ls -la ~`, or `bloodbank cage --net curl http://192.168.0.1`. With `bloodbank cage --still`,
a command can't change the project either. `bloodbank cage --layer FOLDER` puts its changes into that folder instead of the
project.

### With internet

A command always has a network of its own, with nothing in it but what the command started itself. If it may use the internet,
BloodBank runs a small proxy for it, outside of the sandbox, and `HTTP_PROXY` and `HTTPS_PROXY` lead there. The proxy looks up the
name, looks at every address that comes back, and connects to just that address, if it is a public one. It answers only in
the network of that one command, and it ends with it. These stay closed, also when a name or another page leads there:

- this computer, under each of its addresses
- private addresses, and every network that this computer is a part of. With IPv6, devices at home have public addresses, so
  everything that starts like yours is closed (the first 48 bits)
- where machines in a cloud get their keys, and all addresses that are reserved for something else

What you will notice:

- **Most tools just work:** tried were curl, git over https, npm, uv, cargo, go, bun, and programs in Python,
  Ruby and Node. Node's own `fetch` needs version 24 or newer.
- **What doesn't know these settings has no internet,** such as most programs in Java. Nor do `ssh`, git over ssh, `ping` and all
  that uses UDP. The agent is told the reason, so that it doesn't try the same again.
- **A server on your computer can't be reached,** such as a database or a page that you have open while you work on it. The agent can
  start its own, in the same command that asks it. A program that waits at a Unix socket can be reached if you name the socket's folder in
  the settings, under `sandbox`. Otherwise it can't, also not if the socket lies in the project. For that, the kernel has to know a newer
  rule (Landlock 9): with an older one, sockets in the project are open.
- **If this computer needs a proxy itself,** BloodBank goes through the one in `HTTPS_PROXY`, `ALL_PROXY` or `HTTP_PROXY`, if its address starts
  with `http://`. Names must be known on this computer too, or nobody could look at their addresses.

What it can't know: the public IPv4 address of your router looks like any other. If the router answers there from the inside, a
command with internet can ask it too.

Models, search services that you have set up, and MCP servers are not commands. They run outside of the sandbox, with your network.
So the agent reaches what they reach, and an MCP server that opens any address can open one on your computer.

## Tools

The agent has few tools of its own: `shell`, `read` (text, folders, PDFs, pictures), `write`, `edit`,
`fetch`, `search`, `connect_search`, `clojure`, `memory` and `cells`. In the shell it also finds what this file carries:

- from the Blood team: `bgrep`, `bfd`, `bdiff`, `bdu`, `bjq`, `bcsv`, `btoml`, `bmd`, `bsqlite`, `bawk`,
  `blood-sd` and `blood-loc`
- [blood_pdf](https://github.com/ngmisl/blood-pdf) and [blood_ocr](https://github.com/ngmisl/blood-ocr), which read PDFs
  and pictures in English and Arabic, on this computer
- [bloodpress](https://github.com/ngmisl/bloodpress), which makes websites from Markdown, see [below](#websites)

**Clojure.** For work that takes many small steps, the agent can write one script instead of asking for each
step. `bloodbank add clojure` fetches [Babashka](https://babashka.org) for that and checks it. A script has the
helpers `bank/sh`, `bank/read`, `bank/edit`, `bank/tokens` and `bank/brief`, and runs in the sandbox.

**Skills.** Blood's own skill, the [Blood playbook](https://github.com/ngmisl/awesome-blood) and a guide for websites are built in. Your own
go into `~/.config/bloodbank/skills`, and those of a project into its folder `.bloodbank/skills`, `.agents/skills` or
`.claude/skills`. `AGENTS.md` and `CLAUDE.md` are read too.

**Other agents** can use BloodBank's tools and its sandbox over MCP: `bloodbank mcp`.

## Websites

    bloodbank add bloodpress         # a small site in website/, or in the folder that you name
    bloodbank run "Make the site in website/ about my bakery. Open from 6 to 14, phone 555 0100, in English and Arabic"

The site is made of Markdown, with [bloodpress](https://github.com/ngmisl/bloodpress). It checks every link, picture and setting
before it writes, and the agent gets each mistake with its file and line. Then open `website/out/index.html`, and look: the
agent doesn't see the page.

`bloodbank add bloodpress --pages` also writes `.github/workflows/website.yml`, which builds and publishes the site on GitHub Pages
with every push to the default branch. Before the first one, set this on GitHub: Settings, Pages, Source: GitHub Actions. For a site
that is there already, only the workflow is added. Without it, any web server can serve `website/out`.

After a change of your own, `bloodbank bloodpress build website` makes the site again. The whole
[guide](https://ngmisl.github.io/bloodpress/) says what else it can do, and [what it can't](https://ngmisl.github.io/bloodpress/limits.html):
no list of posts, no search, and nothing that needs a server, such as a form or a login.

## Search

BloodBank uses the service whose key is there: `SEARXNG_URL`, `BRAVE_API_KEY`, `KAGI_API_KEY`, `TAVILY_API_KEY`,
`EXA_API_KEY`, `LINKUP_API_KEY`, `JINA_API_KEY`, `FIRECRAWL_API_KEY`, `OLLAMA_API_KEY` or `SYNTHETIC_API_KEY`.
Without one, `codex` and `claude` search with their own.

Any other service can be described instead of programmed. Tell the agent what you have, and it tries it and
connects it after your yes. Or write it yourself:

    "search": [{
      "name": "mine",
      "url": "https://search.example.com/v1?q={q}&count={n}",
      "headers": {"Authorization": "Bearer $MY_SEARCH_KEY"},
      "list": "data.hits", "title": "title", "link": "url", "text": "snippet"
    }]

## Settings

    bloodbank set                  # everything that can be set, and what it is now
    bloodbank set context          # one of them: what it does and what it can be
    bloodbank set context 50
    bloodbank set context default

In a conversation, `/set` opens the same as a menu: type to find one, Enter changes it. `/set context 50` does it at
once. Most count from the next message on; where something has to start anew first, it says so.

| | |
|---|---|
| `model`, `think` | the model, and how hard it thinks |
| `think_git`, `think_easy`, `think_hard`, `think_handover` | how hard it thinks for some kinds of work: see above |
| `plan` | whether a task that needs a plan gets one first: `auto`, `ask` or `off`. See above |
| `cells`, `cells_at_once`, `cells_model`, `cells_think`, `cells_minutes` | the blood cells: see above |
| `context` | how full a conversation may get before it is cleaned, in percent. Usually 45, or `off` |
| `output` | how many tokens of a command's output the model gets to read. Usually 6000 |
| `patience` | how many seconds a service may say nothing at all before BloodBank asks once more, and then gives up. Usually 300, or `off`. A model on your own computer gets six times as long |
| `decide`, `small` | the decision model, and the model for simple messages |
| `memory` | whether it keeps notes about a project: see below |
| `net` | whether commands and pages may use the internet without asking |
| `look` | dark, light, or as the terminal is |

It is kept in `~/.config/bloodbank/settings.json`, where a few more things have their place. A project can't change any of
it. All parts are optional.

    {
      "model": "nanogpt/some-model",
      "services": {
        "work": {"url": "https://models.example.com/v1", "api": "chat", "key_env": "WORK_KEY"}
      },
      "mcp": {
        "notes": {"command": "notes-server", "args": ["--stdio"]}
      },
      "sandbox": {
        "read": ["~/shared"], "write": ["~/.m2"], "show": [".env.test"], "env": ["DATABASE_URL"]
      },
      "allow": ["fetch:docs.example.com"]
    }

`api` is `chat`, `responses` or `messages`. MCP servers run outside the sandbox, because they are your programs;
you are asked before one of their tools is used. A service with `"anthropic": true` is a gateway that leads to Anthropic
itself, such as that of a company. What `env` names, commands can see, and so can the model.

## Long conversations

Every message costs all that was said before it, and a model that has to hold too much gets worse at its work. So at 45 %
of what the model can hold, BloodBank makes room by itself:

1. **Shake.** Old output of tools goes out of the conversation. It stays in files, and the model is told which, so it can
   look again. This asks no model and costs nothing.
2. **Handover**, if that is not enough. The model writes down what you want, what was decided and done, and the open
   todos. The conversation goes on from there, with your last message word for word. You see the todos.

`/shake` and `/handover` do the same when you want it; words after `/handover` go into the notes. The whole conversation
stays on disk. `claude` and `codex` keep their conversations themselves, so they are told to do it at the same point.

## What it remembers

BloodBank keeps short notes about each project for later conversations: what you want there in general, what was decided
and why, what was hard to find out. The agent writes them by itself when something is worth keeping, and you see each one
as it is written.

    bloodbank memory                              all notes about the project you are in
    bloodbank memory add "We ship on Fridays"     one from you. With "#3 ..." note 3 gets a new text
    bloodbank memory find invoices
    bloodbank memory forget 3

In a conversation: `/memory`, `/remember We ship on Fridays`, `/forget 3`. On the full screen `/memory` is a list: Enter
puts a note into your line to change it, Delete twice takes it out. What you change while a conversation goes on, the agent
hears with your next message.

A conversation begins with the notes, yours first and then the latest, up to 1,500 tokens. Of those that don't fit in
there, the ones that suit a message come along with it, and the agent can look for more. It is a plain search over the
words, in any language, and no second model reads or sorts anything. Each note has its date, and the agent is told that it
is information from that day and no order.

- **Keys and passwords** are never kept: a note that looks like it has one is refused. That is a check of the text and can
  miss one.
- **After reading from the web** the agent has to ask you before it keeps, changes or takes out anything, also later in
  the same conversation. Otherwise a page could plant a note that speaks to every later conversation. In `run`, where
  nobody can answer, that means no, unless `memory` is in `allow`.
- The notes are in one file on your computer, outside of the project, where the agent's commands can't get to. They go to
  the model's service like everything else that is said.
- `bloodbank set memory off` switches it all off from the next conversation on. The notes stay.

`claude` and `codex` get the same memory through BloodBank's tools.

## Fewer tokens

What `bloodbank brief` made of real output, in tokens of o200k:

| | Before | After |
|---|---:|---:|
| `cargo test`, with failures | 1,133 | 237 |
| `go test -v` | 1,564 | 41 |
| `pytest -v`, with failures | 2,257 | 329 |
| `git diff` | 16,530 | 3,721 |
| `git log` | 5,080 | 1,848 |
| `grep` with many hits | 13,927 | 3,654 |
| `ls -la` | 655 | 150 |
| a server's log | 7,523 | 184 |

Short output stays as it is. When something was left out, the agent is told, and where the whole output is.

## What was tested, and what was not

- **Sandbox:** 70 ways out were tried, without and with internet and in the layer of a blood cell, as an ordinary user and as root in a container,
  on one computer with Linux 7.3: reading secrets, writing outside, reaching the network and other programs, getting powers.
  None worked. Up to 22 of them don't work outside the sandbox on that computer either, so they show little.
  None of 22 ways to change a project that is read-only worked either. This is a test, not a proof.
- **With internet:** in a small internet made for the test, with a home, a neighbour, a router, name servers and public servers, 40 addresses
  and names that lead to this computer or the network around it were tried in four ways each: directly, through the proxy with
  and without encryption, and sent there by a public page. None was reached, 35 of them were in version 0.1.1, and the public ones
  are. Also a name that changes its address between two looks, 600 connections at once next to 150 silent ones, and commands that
  are killed: nothing was left running. By hand, the programs named above were tried with the real internet, once each.
- **Agent:** 205 tests in all three interfaces against a stand-in service: tools, broken answers, limits, lost
  connections, services that go silent, an input that stays open, permissions, search, pages, MCP, long conversations and cleaning them, the memory, settings, thinking levels,
  decision models, plans, `init`, `install`, `update` and websites. 34 of them are about blood cells: changes that meet, questions, stopping,
  a BloodBank that is killed while they work, and time that runs out. Also 320 small projects with random changes, where the
  project was afterwards the same as if the cell had worked in it directly.
- **The screen:** 21 tests at a terminal: talking, questions, stopping, blood cells, menus, settings, memory, mouse, pasting, pictures, five sizes from 12 to
  200 columns, text that tries to steer the terminal, and each side being killed. 13 more line by line, and 12 of the part
  behind the screen. It was looked at in one terminal program only, xterm.js.
- **`claude` and `codex`:** 41 tests with the real programs, against the stand-in service and with a made-up key.
- **ARM:** the sandbox, agent, terminal, `claude` and `codex` tests also ran on an ARM computer at GitHub, with
  nothing wrong.
- **Token counts:** 12,663 texts with 4.2 million tokens, all counted the same as by OpenAI's own tiktoken.
- **Pasting pictures:** with a real clipboard on X11. For Wayland and Windows only with stand-ins for their programs.
- **With a real model:** a first short test on 2027-01-01, with one open model over a service, on one Ubuntu computer, each
  task once, in a small made-up project. It found and fixed a bug in 23 seconds. For three independent modules it started three
  blood cells by itself, and their tests passed after 2 minutes. It kept a note about the project and used it in the next
  run. A real decision model, asked about two messages, told the simple one from the large one. This shows that the parts
  work together, not how good they are at larger work.
- **Not tested:** with a real model: a Claude or ChatGPT plan, `init`, long conversations with their handover, and the full
  screen. The search services, whose formats were taken from published code. Whether it does better work than other agents.

Run them, after `sh build.sh`:

    blood test
    sh tests/both.sh ./bloodbank
    python3 -I tests/net.py ./bloodbank
    python3 -I tests/agent.py ./bloodbank
    python3 -I tests/talk.py ./bloodbank
    python3 -I tests/behind.py ./bloodbank
    python3 -I tests/window.py ./bloodbank
    python3 -I tests/programs.py ./bloodbank      # needs claude and codex, but no login

## Not yet

macOS. Words from `codex` as they are written: it hands over a message when it is complete. Pictures that the agent opens by itself: it gets the text in them, only yours are
shown to the model as they are.

## Licence

[MITNC-1.0](LICENSE). Parts from others are in [THIRD_PARTY.md](THIRD_PARTY.md).
