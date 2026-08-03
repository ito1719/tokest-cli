# tokest-cli

`tokest-cli` estimates token counts for text files using a small pluggable heuristic. It is useful for quick local checks before sending documents to a model, not for exact billing.

## Why
- Local and dependency-free.
- Per-file totals plus a directory summary.
- JSON output for scripts and review notes.

## Behavior
- `heuristic-v1` counts whitespace chunks, punctuation marks, and a surcharge for long words.
- `chars` uses a four-characters-per-token approximation.
- Common build directories such as `.git`, `__pycache__`, and `node_modules` are skipped.
- Only common text suffixes are scanned.
- Empty files report zero tokens.
- Results are sorted by token count, then path.

## Usage
```
python -m tokest.cli docs/ --model heuristic-v1
python -m tokest.cli docs/ --model chars --json --limit 10
python -m tokest.cli docs/ --min-tokens 50
```
Sample output:
```
model: heuristic-v1
    142  docs/guide.md
     38  docs/notes.txt
total: 180 tokens across 2 files
```

## Caveats
- Estimates vary by language and formatting.
- The scanner does not follow symlinks.
- Unusual text extensions need to be added in code.

## Tests
```
python -m unittest discover -s tests -v
```
