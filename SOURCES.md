# Data, credit and license ledger

Updated 24 December 2026. The [replication manifest](replication/sources.json) and [pilot manifest](superword_leak/sources.json) fix byte sizes, URLs and SHA-256 digests. Redistribution rights depend on each source. The repository includes the research code, tests, write-up and aggregate results. It does not include upstream implementations, source archives, corpus excerpts, tokenizer JSON, model weights or a copied conference template.

## Code and formatting checked before reuse

| Upstream | Visible terms | Action |
|---|---|---|
| [Hayase, Liu et al., tokenizer-attack](https://github.com/alisawuffles/tokenizer-attack) | No root license visible in the repository listing inspected | No code copied, installed or executed. The paper motivated the distinction between inverse inference and forward dependence. No inverse method is implemented. |
| [Liu, Hayase et al., superbpe](https://github.com/PythonNut/superbpe) | MIT | Background only. New Python implementation of the two-stage idea; no source reused. |
| [Liu et al., tokenizers-superbpe](https://github.com/alisawuffles/tokenizers-superbpe) | Apache-2.0 | No patched tokenizer or training code imported. |
| [ACL official style repository](https://github.com/acl-org/acl-style-files) | No root license identified in the reviewed listing | No style or bibliography file vendored. The pilot uses independently specified A4 geometry, two 7.7 cm columns, a 0.6 cm gutter, 2.5 cm margins, and Times-style type based on [the public formatting instructions](https://acl-org.github.io/ACLPUB/formatting.html). Check the target venue's current official template, anonymity, author details, and disclosure requirements before submission. This is a working draft for author review. |

Python's standard library runs the pilot and the replication reference. The second implementation uses C++17 and [pybind11](https://github.com/pybind/pybind11/tree/v3.0.1). Matplotlib 3.10.8 ([license](https://matplotlib.org/stable/project/license.html)) renders figures with DejaVu Sans ([font terms](https://dejavu-fonts.github.io/License.html)). Standard TeX packages and embedded fonts are used through the local typesetting engine, not vendored as source. No project license has been selected.

## Six-panel replication

The new inputs total 915,279,020 bytes in 48 files, with one XML archive per parliamentary language, one release archive per code project and one UTF-8 text per book. The [processing code](replication/prepare.py) and [inventory](results/replication/inventory.json) record filtering and the role splits. Review the underlying sources' terms before reusing or distributing material.

### Parliamentary proceedings

[Europarl](https://www.statmt.org/europarl/) as distributed by [OPUS](https://opus.nlpl.eu/datasets/Europarl), version 8, raw XML archives for Spanish, Italian, Portuguese, Dutch, Swedish and Finnish. Credit [Philipp Koehn, 2005](https://aclanthology.org/2005.mtsummit-papers.11/) for Europarl and [Jörg Tiedemann, 2012](https://aclanthology.org/L12-1246/) for OPUS. The archive license directs users to the terms of the original sources. The 144 date keys are partitioned across panels and roles before reading sentences.

### Software

The links identify the exact released source trees. Code was read as text only. Each training repository contributes to both stages through distinct files. Each language has one held-out repository per panel. The path includes the configured root and the filter also rejects selected filenames, paths and headers.

| Panel | Language | Role | Repository and tag | Path root |
|---|---|---|---|---|
| code1 | C++ | train | [abseil/abseil-cpp · 20240722.0](https://github.com/abseil/abseil-cpp/tree/20240722.0) | `absl` |
| code1 | C++ | train | [facebook/rocksdb · v9.4.0](https://github.com/facebook/rocksdb/tree/v9.4.0) | `.` |
| code1 | C++ | test | [facebook/folly · v2024.05.20.00](https://github.com/facebook/folly/tree/v2024.05.20.00) | `folly` |
| code1 | Java | train | [apache/commons-lang · rel/commons-lang-3.14.0](https://github.com/apache/commons-lang/tree/rel/commons-lang-3.14.0) | `src/main/java` |
| code1 | Java | train | [google/guava · v33.2.1](https://github.com/google/guava/tree/v33.2.1) | `guava/src` |
| code1 | Java | test | [FasterXML/jackson-databind · jackson-databind-2.17.2](https://github.com/FasterXML/jackson-databind/tree/jackson-databind-2.17.2) | `src/main/java` |
| code1 | Python | train | [django/django · 5.1](https://github.com/django/django/tree/5.1) | `django` |
| code1 | Python | train | [sqlalchemy/sqlalchemy · rel_2_0_31](https://github.com/sqlalchemy/sqlalchemy/tree/rel_2_0_31) | `lib/sqlalchemy` |
| code1 | Python | test | [pallets/werkzeug · 3.0.3](https://github.com/pallets/werkzeug/tree/3.0.3) | `src/werkzeug` |
| code2 | C++ | train | [grpc/grpc · v1.63.0](https://github.com/grpc/grpc/tree/v1.63.0) | `src/core` |
| code2 | C++ | train | [zeromq/libzmq · v4.3.5](https://github.com/zeromq/libzmq/tree/v4.3.5) | `src` |
| code2 | C++ | test | [google/re2 · 2024-07-02](https://github.com/google/re2/tree/2024-07-02) | `re2` |
| code2 | Java | train | [apache/commons-io · rel/commons-io-2.16.1](https://github.com/apache/commons-io/tree/rel/commons-io-2.16.1) | `src/main/java` |
| code2 | Java | train | [spring-projects/spring-framework · v6.1.10](https://github.com/spring-projects/spring-framework/tree/v6.1.10) | `.` |
| code2 | Java | test | [google/gson · gson-parent-2.11.0](https://github.com/google/gson/tree/gson-parent-2.11.0) | `gson/src/main/java` |
| code2 | Python | train | [pandas-dev/pandas · v2.2.2](https://github.com/pandas-dev/pandas/tree/v2.2.2) | `pandas` |
| code2 | Python | train | [scikit-learn/scikit-learn · 1.5.1](https://github.com/scikit-learn/scikit-learn/tree/1.5.1) | `sklearn` |
| code2 | Python | test | [numpy/numpy · v2.0.0](https://github.com/numpy/numpy/tree/v2.0.0) | `numpy` |

### Prose

Texts came from the [Project Gutenberg mirror network](https://www.gutenberg.org/MIRRORS.ALL). The links below identify the editions. The manifest fixes the downloaded files by digest. Automatic text updates may change future downloads. Check the [project terms](https://www.gutenberg.org/policy/license.html) and local rights before reuse.

| Panel | Author | Role | Work and edition |
|---|---|---|---|
| books1 | Charles Dickens | anchor | [Great Expectations · #1400](https://www.gutenberg.org/ebooks/1400) |
| books1 | Charles Dickens | continuation | [Oliver Twist · #730](https://www.gutenberg.org/ebooks/730) |
| books1 | Charles Dickens | continuation | [David Copperfield · #766](https://www.gutenberg.org/ebooks/766) |
| books1 | Charles Dickens | test | [A Tale of Two Cities · #98](https://www.gutenberg.org/ebooks/98) |
| books1 | Arthur Conan Doyle | anchor | [The Adventures of Sherlock Holmes · #1661](https://www.gutenberg.org/ebooks/1661) |
| books1 | Arthur Conan Doyle | continuation | [The Return of Sherlock Holmes · #108](https://www.gutenberg.org/ebooks/108) |
| books1 | Arthur Conan Doyle | continuation | [The Memoirs of Sherlock Holmes · #834](https://www.gutenberg.org/ebooks/834) |
| books1 | Arthur Conan Doyle | test | [The Hound of the Baskervilles · #2852](https://www.gutenberg.org/ebooks/2852) |
| books1 | Mark Twain | anchor | [Adventures of Huckleberry Finn · #76](https://www.gutenberg.org/ebooks/76) |
| books1 | Mark Twain | continuation | [The Adventures of Tom Sawyer, Complete · #74](https://www.gutenberg.org/ebooks/74) |
| books1 | Mark Twain | continuation | [A Connecticut Yankee in King Arthur's Court · #86](https://www.gutenberg.org/ebooks/86) |
| books1 | Mark Twain | test | [The Prince and the Pauper · #1837](https://www.gutenberg.org/ebooks/1837) |
| books2 | George Eliot | anchor | [Middlemarch · #145](https://www.gutenberg.org/ebooks/145) |
| books2 | George Eliot | continuation | [Adam Bede · #507](https://www.gutenberg.org/ebooks/507) |
| books2 | George Eliot | continuation | [Silas Marner · #550](https://www.gutenberg.org/ebooks/550) |
| books2 | George Eliot | test | [The Mill on the Floss · #6688](https://www.gutenberg.org/ebooks/6688) |
| books2 | Thomas Hardy | anchor | [Tess of the d'Urbervilles: A Pure Woman · #110](https://www.gutenberg.org/ebooks/110) |
| books2 | Thomas Hardy | continuation | [Far from the Madding Crowd · #107](https://www.gutenberg.org/ebooks/107) |
| books2 | Thomas Hardy | continuation | [The Return of the Native · #122](https://www.gutenberg.org/ebooks/122) |
| books2 | Thomas Hardy | test | [The Mayor of Casterbridge · #143](https://www.gutenberg.org/ebooks/143) |
| books2 | H. G. Wells | anchor | [The war of the worlds · #36](https://www.gutenberg.org/ebooks/36) |
| books2 | H. G. Wells | continuation | [The island of Doctor Moreau · #159](https://www.gutenberg.org/ebooks/159) |
| books2 | H. G. Wells | continuation | [The Invisible Man: A Grotesque Romance · #5230](https://www.gutenberg.org/ebooks/5230) |
| books2 | H. G. Wells | test | [The Time Machine · #35](https://www.gutenberg.org/ebooks/35) |

## Pilot inputs

- **Universal Dependencies 2.15**, training splits. [UD English EWT](https://universaldependencies.org/treebanks/en_ewt/index.html), [UD German GSD](https://universaldependencies.org/treebanks/de_gsd/index.html) and [UD French GSD](https://universaldependencies.org/treebanks/fr_gsd/index.html) list [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The release notices distinguish annotations (and English database rights) from underlying sentence text. See the pinned [English](https://raw.githubusercontent.com/UniversalDependencies/UD_English-EWT/r2.15/README.md), [German](https://raw.githubusercontent.com/UniversalDependencies/UD_German-GSD/r2.15/README.md) and [French](https://raw.githubusercontent.com/UniversalDependencies/UD_French-GSD/r2.15/README.md) notices. The treebank teams, original corpora and Universal Dependencies contributors are credited on those pages. The English resource derives from English Web Treebank and the GSD resources from the Google universal dependencies effort. Local processing uses sentence text only, collapses whitespace, slices 128-byte windows, filters and deduplicates. No modified text is distributed. Consult the source notices before sharing derivative text.
- **Protocol Buffers v25.3**, Protocol Buffers Authors, [BSD 3-Clause license](https://github.com/protocolbuffers/protobuf/blob/v25.3/LICENSE). The gzip archive is read as text data only, never extracted to disk or executed. Selected files up to two million bytes are under `src/google/protobuf/` (.cc), `java/core/src/main/java/com/google/protobuf/` (.java) and `python/google/protobuf/` (.py). Leading lines beginning with # or // are removed, which can also remove preprocessor directives. Code includes comments, identifiers, possible generated files and tests. Source language is not isolated from file role.
- **Project Gutenberg** supplied US public-domain editions of Jane Austen's [Pride and Prejudice, #1342](https://www.gutenberg.org/ebooks/1342), Charles Darwin's [On the Origin of Species, #1228](https://www.gutenberg.org/ebooks/1228), and Alexander Hamilton, James Madison and John Jay's [The Federalist Papers, #1404](https://www.gutenberg.org/ebooks/1404). The loader keeps the region between START/END markers, then splits paragraphs. This retains front matter, including George Saintsbury's preface to the Austen edition. See [Project Gutenberg license and trademark terms](https://www.gutenberg.org/policy/license.html). The editions are not redistributed.
- **University of Washington** [BPE](https://huggingface.co/UW/OLMo2-8B-BPE), [t80k](https://huggingface.co/UW/OLMo2-8B-SuperBPE-t80k), [t160k](https://huggingface.co/UW/OLMo2-8B-SuperBPE-t160k) and [t180k](https://huggingface.co/UW/OLMo2-8B-SuperBPE-t180k) cards each list Apache-2.0. The loader reads only the hash-checked `tokenizer.json` artifacts and never runs model code. The manifest uses fixed revision URLs verified against the original SHA-256 digests. Outputs are structural counts. No hidden training mixture is estimated.

## UW training context

[The paper, Appendix A.1](https://arxiv.org/html/2503.13423v3) describes a 10 GB tokenizer training sample and truncation of outlier documents; [the authors' FAQ](https://superbpe.github.io/faq.html) gives context for the two stages. [UW's subset card](https://huggingface.co/datasets/UW/olmo-mix-1124-subset-p99) describes uniform document sampling, truncating the longest one percent at the 99th percentile, and separate training and evaluation splits. The card lists 164 GB for the published dataset. Only the four tokenizer files enter the structural comparison.

[The OLMo parent mix](https://huggingface.co/datasets/allenai/olmo-mix-1124) lists 3.70 trillion DCLM-Baseline tokens out of 3.90 trillion total, along with research papers, code, math and Wiki sources. These counts describe the parent corpus. They cannot establish the proportions in the tokenizer sample, model training or the four files audited here. Sampling units and truncation matter. The public release comparison in Table 6 establishes only artifact structure. See [RELATED_WORK.md](RELATED_WORK.md) for the research citations.
