# RepoTax

**Bundle-size-style "AI Context Tax" scanner, PR delta reporter, `.aiignore` patch generator, and standalone SVG README badge — in 0 LLM tokens.**

![AI context tax](docs/badge.svg)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-0-34d399)](#)
[![LLM Tokens](https://img.shields.io/badge/LLM_tokens-0-38bdf8)](#)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)](#)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow)](LICENSE)
[![Live Demo](https://img.shields.io/badge/demo-live-a78bfa)](https://nirazitv-del.github.io/repotax/)

Every repository tracks bundle size and test coverage — almost none track how many tokens an AI coding agent burns just to read them. **RepoTax** ranks your top token burners, flags lockfiles/generated fixtures/oversized JSON/SVG bloat, measures PR token deltas, outputs a ready-to-paste `.aiignore` / `.cursorignore` patch, and renders a crisp standalone SVG badge.

> **[Try the interactive SVG badge builder →](https://nirazitv-del.github.io/repotax/)**

---

## Real Dogfood Output

```text
$ python bin/repotax.py scan ../flaggate

RepoTax — ...\flaggate
Grade: B  |  Total: ~45,112 tok (45.1k tok) across 22 files
  Rules (always-loaded): ~0 tok
  Bloat / generated:     ~0 tok
  Source code:           ~42,952 tok
  Docs:                  ~2,160 tok

Top Token Burners:
     6,915 tok  docs/index.html [source]
     6,232 tok  src/flaggate/help_probe.py [source]
     4,955 tok  src/flaggate/verifier.py [source]
     4,834 tok  src/flaggate/dialects.py [source]
     3,929 tok  src/flaggate/flag_extractor.py [source]
```

*Token counts use the standard `len(text) / 4` estimate (0 LLM tokens used). Respects `.gitignore`, `.aiignore`, `.cursorignore`, and `.claudeignore`.*

---

## Quick Start

```bash
git clone https://github.com/nirazitv-del/repotax.git
cd repotax

python bin/repotax.py scan .
python bin/repotax.py scan . --format markdown
python bin/repotax.py badge . -o docs/badge.svg
python bin/repotax.py fix . -o .aiignore
python bin/repotax.py diff ./base ./head
```

---

## GitHub Action (`action.yml`)

```yaml
name: RepoTax
on: [pull_request, push]

jobs:
  context-tax:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: nirazitv-del/repotax@main
        with:
          path: "."
          max-tokens: "120000"
          badge-path: "docs/badge.svg"
```

---

## Grades

| Grade | Est. Repo Tokens | Badge Color |
| :---: | :--- | :--- |
| **A** | `≤ 15k tok` | Emerald |
| **B** | `15k – 50k tok` | Sky |
| **C** | `50k – 120k tok` | Amber |
| **D** | `120k – 250k tok` | Orange |
| **F** | `> 250k tok` | Rose |

---

## Tests

```bash
python -m unittest discover -s tests -v
```

---

## License

[MIT](LICENSE)
