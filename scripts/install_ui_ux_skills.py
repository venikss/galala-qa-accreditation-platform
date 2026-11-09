#!/usr/bin/env python3
"""Register the downloaded UI/UX bundle for Codex without overwriting user edits."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BUNDLE = PROJECT_ROOT / 'docs' / 'ui-ux-skills'
SUPPORTED_FIELDS = {'name', 'description', 'license', 'allowed-tools', 'metadata'}


def adapt(text: str, destination: Path) -> str:
    """Keep source snapshots intact; adapt only the installed entrypoint."""
    _, frontmatter, body = text.split('---', 2)
    meta = yaml.safe_load(frontmatter)
    meta['description'] = meta['description'].replace('<', '').replace('>', '')
    for key in list(meta):
        if key not in SUPPORTED_FIELDS:
            meta.setdefault('metadata', {})['upstream-' + key] = str(meta.pop(key))
    if meta['name'] == 'ui-ux-pro-max':
        body = body.replace('${CLAUDE_PLUGIN_ROOT}/.claude/skills/ui-ux-pro-max', str(destination))
        body = re.sub(r'\bpython (?=["\'])', 'python3 ', body)
    if meta['name'].startswith('accessibility-'):
        body = body.replace('../shared/methodology.md', 'references/accesslint-methodology.md')
        body = (
            '\n\n## Codex tool compatibility\n\n'
            'This imported workflow refers to AccessLint and Chrome DevTools tools. '
            'Check which tools are connected before following tool-specific steps. '
            'If they are unavailable, use Playwright and axe for supported automated '
            'checks and keyboard interaction checks, identify the engine used, and '
            'report manual checks still outstanding. Automated scans do not establish '
            'WCAG conformance. In this project, `cd frontend && npm run test:ui` '
            'runs the configured component checks.\n'
        ) + body
    return '---\n' + yaml.safe_dump(meta, sort_keys=False, allow_unicode=True).strip() + '\n---' + body


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dest', type=Path, default=Path(os.environ.get('CODEX_HOME', str(Path.home() / '.codex'))) / 'skills')
    parser.add_argument('--discovery-root', type=Path, default=Path.home() / '.agents' / 'skills')
    args = parser.parse_args()
    destination = args.dest.expanduser().resolve()
    discovery = args.discovery_root.expanduser().resolve()
    destination.mkdir(parents=True, exist_ok=True)
    discovery.mkdir(parents=True, exist_ok=True)
    manifest = PROJECT_ROOT / 'var' / 'ui-ux-skills-installation.json'
    previous = {entry['installed_path']: entry for entry in json.loads(manifest.read_text())['skills']} if manifest.is_file() else {}
    entries = []
    for source in sorted(BUNDLE.iterdir()):
        entrypoint = source / 'SKILL.md'
        if not entrypoint.is_file():
            continue
        original = entrypoint.read_text()
        meta = yaml.safe_load(original.split('---', 2)[1])
        name = meta['name']
        if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', name):
            raise ValueError(f'Invalid skill name: {name}')
        target = destination / name
        installed_text = adapt(original, target)
        if target.exists():
            current = (target / 'SKILL.md').read_text()
            recorded = previous.get(str(target), {})
            known_install = (
                recorded.get('source_sha256') == hashlib.sha256(original.encode()).hexdigest()
                and recorded.get('installed_sha256') == hashlib.sha256(current.encode()).hexdigest()
            )
            if current not in (original, installed_text) and not known_install:
                raise RuntimeError(f'Preserving modified skill; reconcile manually: {target}')
        else:
            shutil.copytree(source, target)
        (target / 'SKILL.md').write_text(installed_text)
        if name.startswith('accessibility-'):
            reference = BUNDLE / '_shared' / 'accesslint-methodology.md'
            if reference.is_file():
                (target / 'references').mkdir(exist_ok=True)
                shutil.copy2(reference, target / 'references' / reference.name)
        licenses = BUNDLE / '_licenses'
        if licenses.is_dir():
            shutil.copytree(licenses, target / 'source-licenses', dirs_exist_ok=True)
        link = discovery / name
        if link.is_symlink() and link.resolve() == target.resolve():
            pass
        elif link.exists() or link.is_symlink():
            raise RuntimeError(f'Preserving existing discovery path: {link}')
        else:
            link.symlink_to(target, target_is_directory=True)
        entries.append({
            'name': name,
            'source': str(source),
            'installed_path': str(target),
            'source_sha256': hashlib.sha256(original.encode()).hexdigest(),
            'installed_sha256': hashlib.sha256(installed_text.encode()).hexdigest(),
            'requires_extra_tools_for_original_workflow': name.startswith('accessibility-'),
        })
        print(f'Ready: {name}')
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps({'skills': entries}, indent=2) + '\n')
    print(f'{len(entries)} bundled skills registered. Manifest: {manifest}')


if __name__ == '__main__':
    main()
