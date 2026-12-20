# How the build works

The repository has two parts:
`types/`, the Rust crate `dict-cedict` that reads the build, and `builder/`, the Python script that writes it.
The builder is in Python as wordfreq and the jieba segmenter it splits Chinese with have no Rust counterpart.

## The source

MDBG publishes CC-CEDICT as one file that it renews every day, without versions or a history to pin.
So the export is saved in the repository, as `source/cedict_ts.u8`, unchanged, with the line ends of CR LF it has.
Its header names the day of the export, `#! date=`, and the count of its entries, `#! entries=`.
wordfreq and jieba are pinned by `builder/uv.lock`, which the flake reads through uv2nix.
A new release of either changes the frequencies, and is a change of the dataset.

## The build

`builder/build.py` reads the export and writes `result/`:

- `dict-cedict.u8`, [`SCHEMA.md`](SCHEMA.md) says what it holds,
- `NOTICE.md`, from the same values as the header of the dictionary, so the two cannot disagree,
- `LICENSES/`, the text of CC-BY-SA-4.0, from `spdx-license-list-data` of nixpkgs.

The builder stops when CC-CEDICT's header no longer names CC BY-SA 4.0, when wordfreq's README no longer says CC BY-SA 4.0, when the header's count of entries is not the count of the file, and on any line of the export it cannot read.

`nix flake check` builds the dataset, runs the tests of the crate, reads `result/` back through it with its example `read`, and checks the formatting.
CI also rebuilds the dataset with `nix build --rebuild`, which fails when a second build differs from the first.

## When CC-CEDICT changes

1. Save the latest export over `source/cedict_ts.u8`:

   ```sh
   curl -sSfL https://www.mdbg.net/chinese/export/cedict/cedict_1_0_ts_utf-8_mdbg.txt.gz | gunzip > source/cedict_ts.u8
   ```

2. Run `nix build` and `nix flake check`, and compare the new `result/` with the last.
3. Update the day the source was saved in `README.md`.
4. If the format of `dict-cedict.u8` changes, raise `SCHEMA` in `builder/build.py` and in the crate, and release a new major version.

The builder and the crate are copies of those of [dict-handedict](https://github.com/shanzhu-lab/dict-handedict), and a change of the format is made in both.

A release is a tag `v<major>.<minor>.<patch>` on `main`.
The release workflow builds `result/` and attaches it as `dict-cedict-<tag>.tar.gz` with its SHA-256.
