'''Token estimation heuristics and directory scanning.'''

from __future__ import annotations

from pathlib import Path
from typing import Iterable

DEFAULT_MODEL = 'heuristic-v1'
SUPPORTED_MODELS = ('heuristic-v1', 'chars')
TEXT_SUFFIXES = {
    '.cfg',
    '.csv',
    '.ini',
    '.json',
    '.md',
    '.py',
    '.rst',
    '.sh',
    '.toml',
    '.txt',
    '.yaml',
    '.yml',
}
SKIP_DIRS = {
    '.git',
    '.mypy_cache',
    '.venv',
    '__pycache__',
    'build',
    'dist',
    'node_modules',
    'venv',
}
PUNCTUATION = set('.,;:!?()[]{}<>`')


class UnknownModelError(ValueError):
    '''Raised when a model name is not supported.'''


def validate_model(name: str) -> str:
    model = name.strip().lower()
    if model not in SUPPORTED_MODELS:
        supported = ', '.join(SUPPORTED_MODELS)
        raise UnknownModelError(f'unknown model {name!r}; choose one of: {supported}')
    return model


def estimate_tokens(text: str, model: str = DEFAULT_MODEL) -> int:
    '''Estimate the number of tokens in text using model.'''
    if not text:
        return 0
    model = validate_model(model)
    if model == 'chars':
        return max(1, (len(text) + 3) // 4)
    total = 0
    for chunk in text.split():
        total += 1
        total += sum(1 for char in chunk if char in PUNCTUATION)
        if len(chunk) > 8:
            total += (len(chunk) - 1) // 8
    return total


def is_text_candidate(path: Path) -> bool:
    return path.suffix.lower() in TEXT_SUFFIXES


def iter_source_files(root: Path) -> Iterable[Path]:
    '''Yield likely text files below root, skipping common build dirs.'''
    if root.is_file():
        if is_text_candidate(root):
            yield root
        return
    for path in sorted(root.rglob('*')):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if is_text_candidate(path):
            yield path


def estimate_file(path: Path, model: str = DEFAULT_MODEL) -> dict[str, object]:
    '''Return a per-file estimate dictionary.'''
    text = path.read_text(encoding='utf-8', errors='replace')
    return {
        'path': path.as_posix(),
        'tokens': estimate_tokens(text, model),
        'chars': len(text),
        'model': model,
    }


def estimate_path(path: Path, model: str = DEFAULT_MODEL) -> list[dict[str, object]]:
    '''Estimate every text file under path.'''
    model = validate_model(model)
    estimates = []
    for candidate in iter_source_files(path):
        estimates.append(estimate_file(candidate, model))
    estimates.sort(key=lambda item: (-int(item['tokens']), str(item['path'])))
    return estimates


def summarize(estimates: list[dict[str, object]]) -> dict[str, object]:
    '''Build a compact summary for a list of estimates.'''
    total = sum(int(item['tokens']) for item in estimates)
    largest = max(estimates, key=lambda item: int(item['tokens']), default=None)
    return {
        'total_tokens': total,
        'file_count': len(estimates),
        'largest_file': largest['path'] if largest else None,
        'largest_tokens': int(largest['tokens']) if largest else 0,
    }
