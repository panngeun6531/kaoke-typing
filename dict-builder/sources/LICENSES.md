# Data sources and licences

Every source used to build the Kaoke Typing dictionary must be compatible
with GPL-3.0 (GPL, LGPL, MIT, BSD, Apache-2.0, CC0, CC BY, CC BY-SA 4.0).
Nothing from kalaoke.app is used anywhere.

`wordlist.txt` is the union of the word lists below. Each entry is normalized
to modern Lao spelling (ໜ ໝ ຫຼ ຳ), deduplicated, sorted, and dropped if it is
not a run of Lao letters (entries with ໆ, ຯ, spaces, brackets or Latin
letters are skipped). `word_counts.tsv` counts how often each word occurs in
Lao Wikipedia article text, using greedy longest-match segmentation of each
run of Lao syllables against the wordlist. It also adds every syllable that
is not in the wordlist and stands alone at least 3 times. Rebuild both with
`python -m kaoke_dict.fetch_sources --refresh-wordlist`.

## Sources used

| Source | URL | Licence | Retrieved | Words |
|---|---|---|---|---|
| ICU Lao word-break dictionary (`laodict.txt`; Lao Word List by Brian Eugene Wilson and Robert Martin Campbell, version of 2020-11-22) | https://github.com/unicode-org/icu/blob/main/icu4c/source/data/brkitr/dictionaries/laodict.txt | BSD-2-Clause (word list) + Unicode License v3 (ICU file) | 2026-12-14 | 30,550 entries → 30,241 valid after normalization |
| Google language-resources, Lao spell-check list (`lo_spellcheck_dict.txt`) | https://github.com/google/language-resources/blob/master/lo/data_sets/lo_spellcheck_dict.txt | Apache-2.0 ("Unless otherwise noted, all original files are licensed under an Apache License, Version 2.0", repository README) | 2026-12-14 | 21,391 entries → 21,086 valid |
| Lao-English dictionary of the Lao Ministry of Posts and Telecommunications (`lao-eng-dictionary.csv`, version 2012-08-30, `LaoWord` column only) | https://github.com/google/language-resources/tree/master/third_party/lo_dictionary_by_mopt_laos | MIT (© 2015 The E-Government Center, Ministry of Posts and Telecommunications of Laos; LICENSE file shipped with the data and listed in that repository's `third_party/README.md`) | 2026-12-14 | 51,253 headwords → 34,017 unique valid |
| Lao Wikipedia, `lowiki-latest-pages-articles.xml.bz2` (dump file dated 2026-12-01) | https://dumps.wikimedia.org/lowiki/latest/lowiki-latest-pages-articles.xml.bz2 | CC BY-SA 4.0 | 2026-12-14 | Frequency counts only (6,172 articles, 1,680,276 syllables); adds 1,863 non-wordlist single syllables |

Combined: **60,114** words in `wordlist.txt`; **61,977** rows in
`word_counts.tsv`, of which 22,039 occur in Wikipedia and 39,938 are
wordlist-only (count 0).

SHA-256 of the files retrieved on 2026-12-14:

```
3c876934a3fa81031d2333525eafaca6a7c9f842e3b98f18c38880420afb5d36  laodict.txt
27c24315f555b992c89601cecd69b22f57499dcd125837a992a5d0152ab3ee52  lo_spellcheck_dict.txt
4a39036f7d5cc1c9198b48b99d9f325ad91c5da6db0c6559800b9cb83c6c07c0  lao-eng-dictionary.csv
95ae3e0474cf5cbd684e49049949144de68a2e29abb81c697d423ff64f54b793  lowiki-latest-pages-articles.xml.bz2
```

Modifications, as Apache-2.0 §4(b) requires: the Google spell-check list and
the other lists were normalized, filtered and merged into `wordlist.txt` as
described above. Only Wikipedia-derived counts are committed, never
Wikipedia text.

## Sources considered and not used

| Source | Why not used |
|---|---|
| LibreOffice `lo_LA` Hunspell dictionary (https://github.com/LibreOffice/dictionaries/tree/master/lo_LA, LGPL, same authors as the ICU list) | Licence is acceptable, but after normalization it adds no words beyond the ICU list. |
| `github.com/rober42539/lao-dictionary` (the ICU list's upstream) | The repository now reads "Taken Over By Shad0w", so it looks compromised. The same list was taken from ICU's reviewed copy instead. |
| LaoNLP `Lao-Dictionary.txt` (older 2013 version of the Wilson & Campbell list) | Superseded by the ICU copy, and its licence link (code.google.com) is dead. |
| LaoNLP `wiktionary-20210720.txt` | Its file header says CC BY-SA 3.0, which is not acceptable by itself. |
| Current Wiktionary Lao entries | Older content is CC BY-SA 3.0, and the licence of a given entry is unclear, so it is excluded. |
| LaoNLP `lao-wannaphong.txt` (Apache-2.0) | Only 14 entries; not worth a separate source. |
| LaoNLP POS-tagged corpora (`ptagger_*.json`) | No clear licence for the corpus text. |
| Freelang Lao-English dictionary (freelang.net) | Labelled "free of rights", but the download sits behind a separate copyright notice, so the licence is unclear. Its size (51,257 Lao entries, first uploaded 2020) matches the MIT-licensed MoPT dictionary above, which is used instead. |
| SEAlang Lao dictionary | No open licence. |
| kalaoke.app | Prohibited by the project rules. |

## Licence notices

### ICU `laodict.txt` (Wilson & Campbell word list)

```
Copyright (C) 2016 and later: Unicode, Inc. and others.
License & terms of use: http://www.unicode.org/copyright.html
Copyright (c) 2015 International Business Machines Corporation
and others. All Rights Reserved.

Lao Word List from Brian Eugene Wilson, Robert Martin Campbell;
with special thanks to Erik Mundall, Arlyta Keosamone, and Bualong Nyoukmai.

Copyright (C) 2013 Brian Eugene Wilson, Robert Martin Campbell.
All rights reserved.

Redistribution and use in source and binary forms, with or without modification,
are permitted provided that the following conditions are met:

	Redistributions of source code must retain the above copyright notice, this
	list of conditions and the following disclaimer. Redistributions in binary
	form must reproduce the above copyright notice, this list of conditions and
	the following disclaimer in the documentation and/or other materials
	provided with the distribution.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND
ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED
WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE FOR
ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES
(INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES;
LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON
ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
(INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS
SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
```

The ICU data file is also covered by the Unicode License v3. The full text
is in [`licenses/Unicode-3.0.txt`](licenses/Unicode-3.0.txt).

### Google language-resources `lo_spellcheck_dict.txt`

Licensed under the Apache License, Version 2.0. The full text is in
[`licenses/Apache-2.0.txt`](licenses/Apache-2.0.txt) (SPDX license-list
text, without the "How to apply" appendix).

### Lao-English dictionary, Lao Ministry of Posts and Telecommunications

```
The MIT License (MIT)
Copyright (c) 2015 The E-Government Center, Ministry of Posts and
Telecommunications of Laos
Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:
The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.
THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.
```

### Lao Wikipedia

Text © Wikipedia contributors, licensed under CC BY-SA 4.0
(https://creativecommons.org/licenses/by-sa/4.0/). Only word frequency counts
derived from the text are distributed here.
