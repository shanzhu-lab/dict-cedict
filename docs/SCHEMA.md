# The format of `dict-cedict.u8`

The fields are documented in the reader crate, [`types/src/lib.rs`](../types/src/lib.rs).
This file says what spans lines, and why.

## The header

```
#! schema=1
# CC-CEDICT, sorted by word frequency
# …
# License: CC BY-SA 4.0
# …
```

The first line names the schema version, the major version of the releases that hold it.
A reader rejects a file of another version before it reads any other line, as `dict_cedict::read` does.
It is a comment to every reader of CEDICT that does not know it.

The comment lines below it are the credits:
the license, what the build changed, CC-CEDICT and the day of the export, and wordfreq with the sources it asks to be credited.
The file still credits its sources once it leaves `result/`.
The day of the build is in no line, so two builds of one commit are the same file.
An empty line ends the header.

## The entries

```
# 7.79
的 的 [de5] /of; ~'s (possessive particle)/…/
```

Each entry is two lines, with no empty line between entries:
a comment with its Zipf frequency, then the entry in CEDICT format, `traditional simplified [pinyin] /gloss/…/`.
CC-CEDICT has no IDs for its entries, so the comment holds the frequency alone.

The frequency is the base-10 logarithm of how often the simplified headword occurs per billion words, after wordfreq's `large` list of Chinese, with two decimals.
A word that wordfreq splits into parts has no frequency of its own:
wordfreq would estimate one from the parts, which is high for any string of frequent characters.

Every entry of a single character is kept, with 0 where wordfreq has no frequency for it.
An entry of several characters is kept only where its frequency is above 0.
So every entry has a frequency, and the dictionary holds the words worth looking up, without most of CC-CEDICT's names and rare words.

The entries are sorted by frequency, the most frequent first.
Among equals they are sorted by their simplified and traditional headwords, their pinyin and their glosses, so the order does not depend on the export's.

Pinyin and glosses are as CC-CEDICT writes them, with tone numbers and `u:` for `ü`.
