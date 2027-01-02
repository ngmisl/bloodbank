# Parts from others

They keep their own terms; the licence of this project does not change them. A built `bloodbank` carries
all of these notices with it: they are unpacked next to its tools, in the folder `notices`.

## In the source of this repository

### Token counting: Microsoft Tokenizer

`tokens/tokens.blood` and `tokens/cut.blood` are a port of [Microsoft's Tokenizer](https://github.com/microsoft/Tokenizer)
to Blood, changed.

```
MIT License

Copyright (c) Microsoft Corporation.

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE
```

### The table of tokens: OpenAI

`tokens/table.blood` holds the table `o200k_base` from [tiktoken](https://github.com/openai/tiktoken), packed by
`tools/pack_tokens.mjs`.

```
MIT License

Copyright (c) 2022 OpenAI, Shantanu Jain

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## In a program built with `build.sh`

`build.sh` fetches these from their own repositories. None of them is in this one.

- The Blood team's tools, the parts that draw the screen and read Markdown, and Blood's own skill and guides,
  from [Blood](https://github.com/anomalyco/blood), Copyright (c) 2026 Anomaly, MIT License.
- [blood-pdf](https://github.com/ngmisl/blood-pdf) and [blood-ocr](https://github.com/ngmisl/blood-ocr), MITNC-1.0.
  blood-ocr contains trained models and methods from Tesseract and Leptonica, see its own THIRD_PARTY.md.
- [bloodpress](https://github.com/ngmisl/bloodpress) and the pages of its guide, MITNC-1.0.
- The playbook of [Awesome Blood](https://github.com/ngmisl/awesome-blood), MITNC-1.0.

The released files also hold the C library [musl](https://musl.libc.org) (MIT licence). Its notice is `musl-copyright` in the
same folder.

## Not included

- [Babashka](https://github.com/babashka/babashka), which runs Clojure scripts (Eclipse Public License 1.0), is
  fetched from its own releases, and only by `bloodbank add clojure`.
- `claude` (Anthropic) and `codex` (OpenAI) are the programs that you install. They run unchanged, under the
  terms that you have with their makers.

## Ideas

No code was taken from these, but they showed the way:
[rtk](https://github.com/rtk-ai/rtk) for shortening the output of commands, and
[omp](https://github.com/can1357/oh-my-pi) for one place to sign in to every service.
