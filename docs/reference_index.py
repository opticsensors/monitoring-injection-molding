"""Maintain the local source fingerprint and AST lookup indexes (stdlib only).

From the repo root:
    py -3.11 docs/reference_index.py --check
    py -3.11 docs/reference_index.py --refresh

--check only reads files. --refresh writes only the three generated files next
to this script, after the human/assistant has reviewed source and updated notes.
Neither mode imports application modules, connects to hardware or uses network.
"""
import argparse
import ast
import csv
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

DOCS = Path(__file__).resolve().parent
ROOT = DOCS.parent
SNAPSHOT = DOCS / 'source_snapshot.json'
EXTERNAL = (
    '../daq_connectivity/daq_connectivity/__init__.py',
    '../daq_connectivity/daq_connectivity/daq_serial.py',
    '../daq_connectivity/pyproject.toml',
)
TEXT_SUFFIXES = {'.py', '.js', '.json', '.md', '.txt', '.bat', '.toml'}


def git(*args, cwd=ROOT):
    return subprocess.check_output(
        ['git', '-C', str(cwd), *args], stderr=subprocess.PIPE
    ).decode('utf-8')


def source_paths():
    """Git-visible sources/assets only; never walk private runtime directories."""
    names = git('ls-files', '-z', '--cached', '--others', '--exclude-standard')
    paths = set()
    for name in names.split('\0'):
        if not name:
            continue
        path = Path(name)
        # Explicit exclusions also protect against an accidentally tracked secret.
        if path.parts[0] in {'docs', 'data', '.claude', 'logs', 'pending', 'results'}:
            continue
        if path.name == '.env' or path.name.startswith('.env.'):
            continue
        paths.add(path.as_posix())
    return sorted(paths)


def fingerprint(name, scope):
    path = ROOT / name
    result = {'path': name, 'scope': scope, 'exists': path.is_file()}
    if not result['exists']:
        return result
    data = path.read_bytes()
    result.update(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    if path.suffix.lower() in TEXT_SUFFIXES or path.name == '.gitignore':
        try:
            result['lines'] = len(data.decode('utf-8-sig').splitlines())
        except UnicodeDecodeError:
            result['lines'] = None
    return result


def current_files():
    return ([fingerprint(name, 'repository') for name in source_paths()]
            + [fingerprint(name, 'external_boundary') for name in EXTERNAL])


def revision(cwd):
    try:
        return git('rev-parse', 'HEAD', cwd=cwd).strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def check():
    if not SNAPSHOT.exists():
        print('No snapshot. Review sources/update notes, then run --refresh.')
        return 1
    old = json.loads(SNAPSHOT.read_text(encoding='utf-8'))
    if old.get('format_version') != 1:
        print('Unsupported snapshot format; review before refreshing.')
        return 2
    before = {f['path']: f for f in old['files']}
    after = {f['path']: f for f in current_files()}
    differences = []
    for name in sorted(before.keys() | after.keys()):
        if name not in before:
            differences.append(('ADDED', name))
        elif name not in after:
            differences.append(('REMOVED', name))
        elif (before[name].get('exists'), before[name].get('sha256')) != (
                after[name].get('exists'), after[name].get('sha256')):
            differences.append(('CHANGED', name))
    for kind, name in differences:
        print(f'{kind:8} {name}')
    head = revision(ROOT)
    if head != old.get('application_head'):
        print(f'HEAD differs: snapshot={old.get("application_head")} current={head}')
    external_head = revision(ROOT.parent / 'daq_connectivity')
    if external_head != old.get('driver_head'):
        print('Driver HEAD differs; boundary-file hashes above determine source changes.')
    if differences:
        print('Review these changes and update affected prose before --refresh.')
        return 1
    print(f'PASS: all {len(after)} source/asset fingerprints match.')
    print('This detects source changes only; it does not certify prose accuracy, '
          'runtime settings, hardware, or deployed services.')
    return 0


def python_indexes():
    symbols, imports = [], []
    for name in source_paths():
        if not name.endswith('.py') or not (ROOT / name).is_file():
            continue
        tree = ast.parse((ROOT / name).read_text(encoding='utf-8-sig'), filename=name)

        def walk(node, parents=()):
            for child in ast.iter_child_nodes(node):
                if isinstance(child, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                    qualname = '.'.join((*parents, child.name))
                    doc = ast.get_docstring(child) or ''
                    summary = next((line.strip() for line in doc.splitlines() if line.strip()), '')
                    kind = 'class' if isinstance(child, ast.ClassDef) else 'function'
                    symbols.append([name, qualname, kind, child.lineno,
                                    child.end_lineno, summary])
                    walk(child, (*parents, child.name))
                else:
                    walk(child, parents)

        walk(tree)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append([name, node.lineno, alias.name, '', alias.asname or ''])
            elif isinstance(node, ast.ImportFrom):
                module = '.' * node.level + (node.module or '')
                for alias in node.names:
                    imports.append([name, node.lineno, module, alias.name, alias.asname or ''])
    return (sorted(symbols, key=lambda row: (row[0], row[3])),
            sorted(imports, key=lambda row: (row[0], row[1], row[2], row[3])))


def write_tsv(name, header, rows):
    with (DOCS / name).open('w', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
        writer.writerow(header)
        writer.writerows(rows)


def refresh():
    # Parse everything before replacing any index, so syntax failures are visible.
    symbols, imports = python_indexes()
    files = current_files()
    snapshot = {
        'format_version': 1,
        'generated_utc': datetime.now(timezone.utc).isoformat(),
        'note': 'Mechanical source snapshot only. Human review dates/scope live in review-log.md.',
        'application_head': revision(ROOT),
        'driver_head': revision(ROOT.parent / 'daq_connectivity'),
        'hash_algorithm': 'SHA-256 of exact file bytes (including line endings)',
        'scope': 'Git-visible repository files except private/runtime/docs paths; '
                 'three explicit sibling driver boundary files. No .env contents.',
        'files': files,
    }
    write_tsv('symbols.tsv', ['file', 'symbol', 'kind', 'start_line', 'end_line', 'summary'], symbols)
    write_tsv('imports.tsv', ['file', 'line', 'module', 'imported_name', 'alias'], imports)
    SNAPSHOT.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'Refreshed {len(files)} fingerprints, {len(symbols)} symbols, {len(imports)} imports.')
    print('Prose was not updated. Refresh is appropriate only after reviewing changes.')
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true', help='Read-only source freshness check.')
    mode.add_argument('--refresh', action='store_true', help='Rewrite local indexes after source/prose review.')
    args = parser.parse_args()
    return check() if args.check else refresh()


if __name__ == '__main__':
    sys.exit(main())
