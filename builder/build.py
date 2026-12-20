"""Cut CC-CEDICT to the words wordfreq knows and sort it by Zipf frequency."""

import argparse
import re
import shutil
import sys
import warnings
from collections.abc import Callable
from dataclasses import dataclass
from importlib.metadata import metadata
from pathlib import Path

SCHEMA = 1
FILE = "dict-cedict.u8"
REPOSITORY = "https://github.com/shanzhu-lab/dict-cedict"

CEDICT_URL = "https://www.mdbg.net/chinese/dictionary?page=cc-cedict"
CEDICT_EXPORT = (
    "https://www.mdbg.net/chinese/export/cedict/cedict_1_0_ts_utf-8_mdbg.txt.gz"
)
CEDICT_EDITOR = "https://cc-cedict.org/editor/editor.php"
CEDICT_LICENSE_HEADER = "https://creativecommons.org/licenses/by-sa/4.0/"

WORDFREQ_URL = "https://github.com/rspeer/wordfreq"
WORDFREQ_LICENSE_README = "Creative Commons Attribution-ShareAlike 4.0"
WORDFREQ_DOI = "https://doi.org/10.5281/zenodo.7199437"
WORDLIST = "large"
SUBTLEX_URL = (
    "https://www.ugent.be/pp/experimentele-psychologie/en/research/documents/subtlexch"
)

LICENSE = "CC-BY-SA-4.0"
LICENSE_URL = "https://creativecommons.org/licenses/by-sa/4.0/"
LICENSES = (LICENSE,)

ENTRY_RE = re.compile(r"^(\S+) (\S+) \[([^\]]*)\] (/.*/)$")
META_RE = re.compile(r"^#! (\w+)=(.*)$")


@dataclass(frozen=True)
class Entry:
    traditional: str
    simplified: str
    pinyin: str
    glosses: str


@dataclass(frozen=True)
class Export:
    date: str
    license: str
    entries: list[Entry]


@dataclass(frozen=True)
class Build:
    date: str
    wordfreq_version: str
    kept: int
    total: int


def parse(path: Path) -> Export:
    """Return the entries of a CC-CEDICT export, with the fields of its header."""
    fields = {}
    entries = []
    with path.open(encoding="utf-8", newline="") as f:
        for raw in f:
            line = raw.removesuffix("\n").removesuffix("\r")
            if m := META_RE.match(line):
                fields[m[1]] = m[2]
            elif line and not line.startswith("#"):
                m = ENTRY_RE.match(line)
                if m is None:
                    raise ValueError(f"Malformed entry: {line!r}")
                entries.append(Entry(*m.groups()))
    for field in ("date", "license", "entries"):
        if field not in fields:
            sys.exit(f"build.py: CC-CEDICT's header has no `#! {field}=`")
    if int(fields["entries"]) != len(entries):
        sys.exit(
            f"build.py: CC-CEDICT's header counts {fields['entries']} entries, "
            f"the file holds {len(entries)}"
        )
    return Export(fields["date"], fields["license"], entries)


def comment_block(text: str) -> str:
    return "".join(f"# {line}".rstrip() + "\n" for line in text.splitlines())


def header(build: Build) -> str:
    return f"#! schema={SCHEMA}\n" + comment_block(f"""\
CC-CEDICT, sorted by word frequency
Community maintained free Chinese-English dictionary,
with the word frequencies of wordfreq.
As of: {build.date}

License: CC BY-SA 4.0
{LICENSE_URL}

Made with dict-cedict
{REPOSITORY}

Changes to the original:
- Every entry has the Zipf frequency of its simplified headword after
  wordfreq (list "{WORDLIST}" of the language "zh").
  Zipf = log10(occurrences per billion words).
  0 = not in wordfreq as one word. For a word that wordfreq splits, the
  frequency it estimates from the parts is not taken: it is high for any
  string of frequent characters.
- Entries of more than one character with the Zipf frequency 0 are left out.
  Every entry of a single character is kept.
- The entries are sorted by Zipf frequency, the most frequent first.
- The header of the original is replaced by this one, and its lines
  "#! <field>=<value>" are left out.
- The lines end in LF, where the original ends them in CR LF.

Format: compatible with the CEDICT format. The first line "#! schema={SCHEMA}"
names the version of the format. Every entry is preceded by the comment
line "# <Zipf frequency>", such as "# 7.79".


Source of the entries: CC-CEDICT
{CEDICT_URL}
Published by MDBG under the license CC BY-SA 4.0
{CEDICT_LICENSE_HEADER}
Saved from {CEDICT_EXPORT}
as of {build.date}

Referenced works:
CEDICT - Copyright (C) 1997, 1998 Paul Andrew Denisowski

Additions and corrections can be sent through:
{CEDICT_EDITOR}


Source of the word frequencies: wordfreq {build.wordfreq_version} by Robyn Speer
{WORDFREQ_URL}
Data licensed under CC BY-SA 4.0 (code under Apache 2.0).
Robyn Speer. (2022). rspeer/wordfreq: v3.0 (v3.0.2). Zenodo.
{WORDFREQ_DOI}

wordfreq contains data from:
- Google Books Ngrams, http://books.google.com/ngrams
- Google Books Syntactic Ngrams,
  http://commondatastorage.googleapis.com/books/syntactic-ngrams/index.html
- The Leeds Internet Corpus, University of Leeds Centre for Translation Studies,
  http://corpus.leeds.ac.uk/list.html
- Wikipedia, http://www.wikipedia.org
- ParaCrawl, https://paracrawl.eu
- OPUS OpenSubtitles 2018, http://opus.nlpl.eu/OpenSubtitles.php, from the
  OpenSubtitles project, http://www.opensubtitles.org/
- SUBTLEX-CH: Cai, Q., & Brysbaert, M. (2010). SUBTLEX-CH: Chinese word and
  character frequencies based on film subtitles. PLoS One, 5(6), e10729.
  SUBTLEX is freely available at
  {SUBTLEX_URL}
- NewsCrawl 2014, GlobalVoices, OSCAR, Twitter and the word list of the
  Jieba segmenter, https://github.com/fxsjy/jieba
""")


def license_link(identifier: str) -> str:
    return f"[`{identifier}`](LICENSES/{identifier}.txt)"


def notice(build: Build) -> str:
    return f"""\
# Notice

## `{FILE}`

CC-CEDICT, the Chinese-English dictionary, in CEDICT format,
with the Zipf frequency of each entry after wordfreq, the most frequent first:
{build.kept} of its {build.total} entries.
The header of the file carries the same credits.

- Source of the entries: CC-CEDICT, {CEDICT_URL}, saved from {CEDICT_EXPORT} as of {build.date}.
- Author: MDBG and the contributors of CC-CEDICT, after CEDICT by Paul Andrew Denisowski.
- License of the source: {license_link(LICENSE)}, {LICENSE_URL}.
- Source of the frequencies: wordfreq {build.wordfreq_version}, {WORDFREQ_URL}, its "{WORDLIST}" list of Chinese.
- Author: Robyn Speer, {WORDFREQ_DOI}.
  wordfreq holds data from Google Books Ngrams (http://books.google.com/ngrams), Google Books Syntactic Ngrams,
  the Leeds Internet Corpus, Wikipedia, ParaCrawl, OPUS OpenSubtitles 2018 from the OpenSubtitles project
  (http://www.opensubtitles.org/), NewsCrawl 2014, GlobalVoices, OSCAR, Twitter and the word list of Jieba,
  and from SUBTLEX-CH by Qing Cai and Marc Brysbaert, which is freely available data, at {SUBTLEX_URL}.
- License of the frequencies: {license_link(LICENSE)}, {LICENSE_URL}.
- License: {license_link(LICENSE)}, {LICENSE_URL}, the license of CC-CEDICT and of wordfreq's data.
- Changed by dict-cedict, {REPOSITORY}:
  - Each entry has the Zipf frequency of its simplified headword after wordfreq,
    the base-10 logarithm of its count per billion words.
    A word that wordfreq splits into parts counts as 0, and so does a word it does not know.
  - Of the entries of more than one character, those of frequency 0 are left out.
    Every entry of a single character is kept.
  - The entries are sorted by frequency, the most frequent first.
  - Each entry is preceded by the comment `# <Zipf frequency>`,
    the first line of the file is `#! schema={SCHEMA}`, the header of the original is replaced by one with these credits,
    and the lines end in LF, where the original ends them in CR LF.
"""


def zipf_of() -> Callable[[str], float]:
    warnings.filterwarnings("ignore", category=SyntaxWarning)
    import jieba  # noqa: PLC0415
    from wordfreq import tokenize, zipf_frequency  # noqa: PLC0415

    jieba.setLogLevel(60)

    def zipf(word: str) -> float:
        if len(tokenize(word, "zh")) != 1:
            return 0.0
        return zipf_frequency(word, "zh", wordlist=WORDLIST)

    return zipf


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input", type=Path, required=True, help="CC-CEDICT cedict_ts.u8"
    )
    parser.add_argument(
        "--licenses", type=Path, required=True, help="the folder of license texts"
    )
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    meta = metadata("wordfreq")
    if WORDFREQ_LICENSE_README not in str(meta.json.get("description", "")):
        sys.exit("build.py: wordfreq's README no longer says CC BY-SA 4.0, check it")
    export = parse(args.input)
    if export.license != CEDICT_LICENSE_HEADER:
        sys.exit(f"build.py: CC-CEDICT is now licensed {export.license!r}, check it")

    zipf = zipf_of()
    scored = ((zipf(e.simplified), e) for e in export.entries)
    kept = [(z, e) for z, e in scored if z > 0 or len(e.simplified) == 1]
    ranked = sorted(
        kept,
        key=lambda x: (
            -x[0],
            x[1].simplified,
            x[1].traditional,
            x[1].pinyin,
            x[1].glosses,
        ),
    )
    build = Build(
        date=export.date,
        wordfreq_version=meta["Version"],
        kept=len(ranked),
        total=len(export.entries),
    )

    (args.out / "LICENSES").mkdir(parents=True)
    with (args.out / FILE).open("w", encoding="utf-8") as f:
        f.write(header(build) + "\n")
        f.writelines(
            f"# {z:.2f}\n{e.traditional} {e.simplified} [{e.pinyin}] {e.glosses}\n"
            for z, e in ranked
        )
    (args.out / "NOTICE.md").write_text(notice(build), encoding="utf-8")
    for identifier in LICENSES:
        name = f"{identifier}.txt"
        shutil.copyfile(args.licenses / name, args.out / "LICENSES" / name)


if __name__ == "__main__":
    main()
