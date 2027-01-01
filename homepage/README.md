# The homepage of BloodBank

https://ngmisl.github.io/bloodbank/ is made with [bloodpress](https://github.com/ngmisl/bloodpress) from the content here.

| | |
|---|---|
| `site.toml` | name, address, menu, footer |
| `pages/` | the texts, in Markdown |
| `files/` | pictures, icons and the scripts of the demos, copied as they are |
| `demos/` | the two demos and the moving cells, in Blood. `sh demos/build.sh` compiles them to `files/wasm.js` |
| `site/` | the finished page. Don't edit it, it is replaced as a whole |

After a change, build it and commit both:

```sh
bloodpress build homepage -o homepage/site
```

Facts and numbers come from the README of the repository. If they change there, change them in `pages/` too.
`.github/workflows/pages.yml` publishes `homepage/site/` whenever it changes on `main`.
