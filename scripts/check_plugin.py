#!/usr/bin/env python3
"""Read-only structural checks for the OpenAS bundle (not a Claude client emulator)."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys


def metadata(path):
    text = path.read_text(encoding='utf-8')
    if not text.startswith('---\n') or '\n---\n' not in text[4:]:
        raise ValueError(f'Missing frontmatter: {path}')
    header = text.split('---', 2)[1]
    fields = {}
    for key in ('name', 'description'):
        matches = list(re.finditer(r'^' + key + r':\s*(.+)$', header, re.MULTILINE))
        match = matches[0] if len(matches) == 1 else None
        if not match or not match.group(1).strip():
            raise ValueError(f'Missing {key}: {path}')
        fields[key] = match.group(1).strip().strip('\"\'')
    if not re.fullmatch(r'[a-z][a-z0-9-]{0,63}', fields['name']):
        raise ValueError(f'Invalid metadata name: {path}')
    if any(c in fields['description'] for c in '<>'):
        raise ValueError(f'Angle brackets in description: {path}')
    return fields


def check_translations(root):
    """Check coverage and reviewed file pairs, not linguistic equivalence."""
    root = Path(root).resolve()
    policy = module(root/'workflows/workflow_policy.py', 'plugin_translation_policy')
    entries = policy.skill_entries(root)
    manifest = root/'references/translations.json'
    if not manifest.exists():
        if any(path.with_name('SKILL.en.md').is_file() for path in entries.values()):
            raise ValueError('Missing translation manifest for bilingual skills')
        return 0
    data = json.loads(manifest.read_text(encoding='utf-8'))
    if not isinstance(data, dict) or data.get('version') != 1 or not isinstance(data.get('entries'), list):
        raise ValueError('Invalid translation manifest')
    expected = {
        p.relative_to(root).as_posix(): p.with_name('SKILL.en.md').relative_to(root).as_posix()
        for p in entries.values()
        if p.parent.name != 'reverse-engineer-anything'  # Retain vendored upstream English.
    }
    expected.update({p.relative_to(root).as_posix(): f'references/en/agents/{p.name}'
                     for p in (root/'agents').glob('*.md')})
    expected.update({f'references/{name}.md': f'references/{name}.en.md'
                     for name in ('team-contract', 'project-context', 'implementation-readiness',
                                  'evidence-policy', 'engineering-methods', 'verification-first')})
    expected.update({'README.md': 'README.en.md', 'workflows/README.md': 'workflows/README.en.md'})
    for source in ('integrations/README.md', 'integrations/QUICKSTART.md',
                   'integrations/github/README.md', 'integrations/playwright/README.md',
                   'integrations/context7/README.md', 'integrations/rea/README.md',
                   'memory/README.md', 'memory/learning.md'):
        path = Path(source)
        expected[source] = path.with_name(path.stem + '.en.md').as_posix()
    seen = set()
    for entry in data['entries']:
        if not isinstance(entry, dict):
            raise ValueError('Invalid translation entry')
        source, target = entry.get('source'), entry.get('target')
        if not isinstance(source, str) or source in seen or expected.get(source) != target:
            raise ValueError(f'Unexpected or duplicate translation pair: {source}')
        seen.add(source)
        for field, rel in (('source_sha256', source), ('target_sha256', target)):
            path = root/rel
            if not path.is_file():
                raise ValueError(f'Missing translation file: {rel}')
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest != entry.get(field):
                raise ValueError(f'Translation needs review after file changes: {rel}')
        if source.startswith('skills/'):
            if metadata(root/source)['name'] != metadata(root/target)['name']:
                raise ValueError(f'Translated skill ID mismatch: {target}')
    if seen != set(expected):
        raise ValueError(f'Missing translation pairs: {sorted(set(expected) - seen)}')
    return len(seen)


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def check(root):
    root = Path(root).resolve()
    manifest = json.loads((root/'.claude-plugin/plugin.json').read_text())
    if not re.fullmatch(r'[a-z][a-z0-9-]*', manifest.get('name', '')):
        raise ValueError('Invalid plugin name')
    if not re.fullmatch(r'\d+\.\d+\.\d+', manifest.get('version', '')):
        raise ValueError('Expected release version x.y.z')
    if set(manifest) - {'name','version','description','author','repository','keywords','skills'}:
        raise ValueError('Unexpected manifest fields; update checks before extending components')
    paths = list(root.rglob('*'))
    for p in paths:
        if p.is_symlink():
            raise ValueError(f'Package must be self-contained; symlink: {p}')
    files = [p for p in paths if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc']
    skills = []
    policy = module(root/'workflows/workflow_policy.py', 'plugin_routing_gate')
    entries = policy.skill_entries(root)
    unregistered = {p for p in files if p.name == 'SKILL.md' and root/'skills' in p.parents} - set(entries.values())
    if unregistered:
        raise ValueError(f'Unregistered skill files: {sorted(p.relative_to(root).as_posix() for p in unregistered)}')
    for name, p in entries.items():
        info = metadata(p)
        if info['name'] != name:
            raise ValueError(f'Skill name/directory mismatch: {p}')
        skills.append(info['name'])
    agents = []
    for p in sorted((root/'agents').glob('*.md')):
        info = metadata(p)
        if info['name'] != p.stem:
            raise ValueError(f'Agent name/file mismatch: {p}')
        agents.append(info['name'])
    if not skills or not agents:
        raise ValueError('No skills or agents')
    routing = policy.validate_registry(root)
    translations = check_translations(root)
    for p in files:
        if p.suffix != '.md':
            continue
        for link in re.findall(r'\]\(([^)]+)\)', p.read_text(encoding='utf-8')):
            if re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*:', link) or link.startswith('#'):
                continue
            target = link.split('#',1)[0]
            if not target or not (p.parent/target).exists():
                raise ValueError(f'Broken relative link {link}: {p}')
    content = hashlib.sha256()
    for p in sorted(files):
        rel = p.relative_to(root).as_posix()
        content.update(rel.encode()); content.update(b'\0'); content.update(p.read_bytes()); content.update(b'\0')
    return {'name':manifest['name'], 'version':manifest['version'], 'skills':skills, 'translations':translations,
            'agents':agents, 'routing':routing, 'files':len(files), 'sha256':content.hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', nargs='?', type=Path, default=Path(__file__).resolve().parents[1]/'plugins/openas')
    parser.add_argument('--memory', action='append', default=[], type=Path, help='Read-only memory schema and lifecycle audit')
    parser.add_argument('--evidence', action='append', default=[], type=Path, help='Read-only tiered host-evidence completeness gate')
    args = parser.parse_args()
    try:
        result = check(args.path)
        memory = module(args.path/'skills/project-memory/scripts/project_memory.py', 'plugin_memory_gate')
        for path in args.memory:
            memory.validate_store(json.loads(path.read_text(encoding='utf-8')))
        policy = module(args.path/'workflows/workflow_policy.py', 'plugin_evidence_gate')
        for path in args.evidence:
            policy.check_evidence(json.loads(path.read_text(encoding='utf-8')))
        result.update(memory_stores_checked=len(args.memory), evidence_receipts_checked=len(args.evidence))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
