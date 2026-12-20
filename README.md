# dict-cedict

[![CI](https://github.com/shanzhu-lab/dict-cedict/actions/workflows/ci.yml/badge.svg)](https://github.com/shanzhu-lab/dict-cedict/actions/workflows/ci.yml)

`dict-cedict` builds [CC-CEDICT](https://www.mdbg.net/chinese/dictionary?page=cc-cedict) into a Chinese–English dictionary in CEDICT format, each entry with its Zipf frequency after [wordfreq](https://github.com/rspeer/wordfreq), the most frequent first. It leaves out the words of several characters that wordfreq has no frequency for, names among them, and keeps every entry of a single character. The data is the work of MDBG and the contributors of CC-CEDICT and of Robyn Speer, and is under [CC-BY-SA-4.0](https://creativecommons.org/licenses/by-sa/4.0/).

## Contents

`nix build` writes `result/`:

| File             | Holds                                                       |
| ---------------- | ----------------------------------------------------------- |
| `dict-cedict.u8` | the dictionary, an entry per line, each under its frequency |
| `NOTICE.md`      | the source, author and license of each file                 |
| `LICENSES/`      | the text of each license                                    |

[`docs/SCHEMA.md`](docs/SCHEMA.md) describes the format.

## Usage

Download the archive of a [release](https://github.com/shanzhu-lab/dict-cedict/releases). Releases follow Semantic Versioning, and the major version is the schema version of the build.

With Nix, build it, or take the flake as an input and use its `packages.<system>.default`:

```sh
nix build github:shanzhu-lab/dict-cedict
```

From Rust, read it through the crate, pinned to a commit:

```toml
dict-cedict = { git = "https://github.com/shanzhu-lab/dict-cedict", rev = "<commit>" }
```

## Development

```sh
nix develop            # the dev shell, or `direnv allow` once
nix build              # result/
nix flake check        # the build, the tests and the formatting
nix fmt                # format every file
prek install           # run the hooks before every commit
prek run --all-files   # run them by hand
curl -sSfL https://www.mdbg.net/chinese/export/cedict/cedict_1_0_ts_utf-8_mdbg.txt.gz | gunzip > source/cedict_ts.u8   # save the latest export
```

[`docs/BUILD.md`](docs/BUILD.md) says how the build works.

## Sources

| Source                                                              | Author                    | License                                                         | Pinned by                        |
| ------------------------------------------------------------------- | ------------------------- | --------------------------------------------------------------- | -------------------------------- |
| [CC-CEDICT](https://www.mdbg.net/chinese/dictionary?page=cc-cedict) | MDBG and the contributors | [CC-BY-SA-4.0](https://creativecommons.org/licenses/by-sa/4.0/) | `source/`, saved 2026-12-20      |
| [wordfreq](https://github.com/rspeer/wordfreq)                      | Robyn Speer               | [CC-BY-SA-4.0](https://creativecommons.org/licenses/by-sa/4.0/) | `builder/uv.lock`, as `wordfreq` |

CC-CEDICT asks that an adaptation credits it and is shared under the same license. wordfreq asks that its frequencies go nowhere without the credits of its own sources, which the header of the dictionary and `NOTICE.md` carry.

## License

The data in `result/` is the work of MDBG and the contributors of CC-CEDICT and of Robyn Speer, and is under [CC-BY-SA-4.0](https://creativecommons.org/licenses/by-sa/4.0/). `result/NOTICE.md` names the license of each file. The saved source is under the same license. Only the code is under [MIT](types/LICENSE-MIT) or [Apache-2.0](types/LICENSE-APACHE), at your option. [`REUSE.toml`](REUSE.toml) states the license of every file.
