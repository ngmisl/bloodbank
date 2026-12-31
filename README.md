# BloodBank

[![CI](https://github.com/ngmisl/bloodbank/actions/workflows/ci.yml/badge.svg)](https://github.com/ngmisl/bloodbank/actions/workflows/ci.yml)
[![Blood: latest](https://img.shields.io/github/v/tag/anomalyco/blood?filter=v*&sort=semver&label=latest%20Blood&color=7a1f2b)](https://github.com/anomalyco/blood/releases)
[![Licence: MITNC-1.0](https://img.shields.io/badge/licence-MITNC--1.0-blue)](LICENSE)
[![Awesome Blood](https://img.shields.io/badge/Awesome-Blood-7a1f2b)](https://ngmisl.github.io/awesome-blood/)

An agent for your terminal, written in [Blood](https://github.com/anomalyco/blood). It works with the plan
or the key that you already have, and every command it runs is locked into a sandbox.

- **Your plan or your key.** ChatGPT and Claude plans through the makers' own programs, or a key for
  OpenAI, Anthropic, NanoGPT, OpenRouter and others, or a model on your own computer.
- **A sandbox that is always on.** Commands see the project and nothing else of yours, write only there, and
  have no internet until you say yes. If the sandbox can't be built, nothing runs.
- **Fewer tokens.** Long output comes back short, with every error still in it, and the whole output is
  kept in a file. Tokens are counted exactly, not guessed.
- **One file.** The Blood team's tools, a PDF reader, a reader for pictures, the Blood skill and the Blood
  playbook are inside.
- **Search with what you have.** Any search service can be connected, also by the agent itself.

Linux only, for now.

## Start

    git clone https://github.com/ngmisl/bloodbank && cd bloodbank
    sh build.sh                      # needs Blood, git and a C compiler; about a minute
    ./bloodbank doctor               # what works on this computer, and what to do about the rest
    ./bloodbank login                # which plans and keys are there

Put the file `bloodbank` somewhere in your `PATH`, go to the folder of a project, and:

    bloodbank                        talk with an agent about the project
    bloodbank run "TASK"             one task, then end. What comes in over a pipe is added to it
    bloodbank run -c "MORE"          go on with the last conversation here
    bloodbank use SERVICE/MODEL      the model for next time

`bloodbank help` lists the rest. In a talk, `/help` does.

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

Known by name: openai, anthropic, nanogpt, openrouter, gemini, groq, deepseek, mistral, xai, together,
fireworks, cerebras, moonshot, zai, minimax, and on this computer ollama, lmstudio, llamacpp, vllm. Any other
service that speaks like OpenAI or Anthropic goes into the settings.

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
- reach the internet or servers on this computer, unless you allow it
- leave anything running

For internet, for opening pages and for tools of other programs it asks: yes, always in this project, or no.
`--net` says yes to the internet beforehand, `--yes` says yes to every question. The sandbox stays on with both.

With internet allowed, a command can send out what it can read, and that is the project. The sandbox protects
your computer, not the project from the agent that works on it: keep it in git. A flaw in the Linux kernel could
also be a way out, as with every sandbox of this kind.

To try it yourself: `bloodbank cage ls -la ~`.

## Tools

The agent has few tools of its own: `shell`, `read` (text, folders, PDFs, pictures), `write`, `edit`,
`fetch`, `search`, `connect_search` and `clojure`. In the shell it also finds what this file carries:

- from the Blood team: `bgrep`, `bfd`, `bdiff`, `bdu`, `bjq`, `bcsv`, `btoml`, `bmd`, `bsqlite`, `bawk`,
  `blood-sd` and `blood-loc`
- [blood_pdf](https://github.com/ngmisl/blood-pdf) and [blood_ocr](https://github.com/ngmisl/blood-ocr), which read PDFs
  and pictures in English and Arabic, on this computer

**Clojure.** For work that takes many small steps, the agent can write one script instead of asking for each
step. `bloodbank add clojure` fetches [Babashka](https://babashka.org) for that and checks it. A script has the
helpers `bank/sh`, `bank/read`, `bank/edit`, `bank/tokens` and `bank/brief`, and runs in the sandbox.

**Skills.** Blood's own skill and the [Blood playbook](https://github.com/ngmisl/awesome-blood) are built in. Your own
go into `~/.config/bloodbank/skills`, and those of a project into its folder `.bloodbank/skills`, `.agents/skills` or
`.claude/skills`. `AGENTS.md` and `CLAUDE.md` are read too.

**Other agents** can use BloodBank's tools and its sandbox over MCP: `bloodbank mcp`.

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

In `~/.config/bloodbank/settings.json`. A project can't change any of it. All parts are optional.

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
you are asked before one of their tools is used. What `env` names, commands can see, and so can the model.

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

- **Sandbox:** 60 ways out were tried, twice each, as root and as an ordinary user, on one computer with
  Linux 6.18: reading secrets, writing outside, reaching the network and other programs, getting powers.
  None worked. Up to 19 of them don't work outside the sandbox on that computer either, so they show little.
  This is a test, not a proof.
- **Agent:** 85 tests in all three interfaces against a stand-in service: tools, broken answers, limits, lost
  connections, permissions, search, pages, MCP, long conversations. 7 tests at a terminal.
- **`claude` and `codex`:** 21 tests with the real programs, against the stand-in service and with a made-up key.
- **ARM:** the sandbox, agent, terminal, `claude` and `codex` tests also ran on an ARM computer at GitHub, with
  nothing wrong. Only the agent's test with a Clojure script was left out there.
- **Token counts:** 12,663 texts with 4.2 million tokens, all counted the same as by OpenAI's own tiktoken.
- **Not tested:** a real plan or key, and so no real model has worked in it yet. The search services, whose formats
  were taken from published code. Clojure scripts on ARM. Whether it does better work than other agents.

Run them, after `sh build.sh`:

    blood test
    sh tests/both.sh ./bloodbank
    python3 -I tests/agent.py ./bloodbank
    python3 -I tests/talk.py ./bloodbank
    python3 -I tests/programs.py ./bloodbank      # needs claude and codex, but no login

## Not yet

macOS. Several agents at once. Pictures sent to the model as pictures: it gets their text.

## Licence

[MITNC-1.0](LICENSE). Parts from others are in [THIRD_PARTY.md](THIRD_PARTY.md).
