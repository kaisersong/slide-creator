"""Opt-in whole-fact pagination after actual browser clipping; no content rewrite."""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path


def paginate_clipped_brief(brief: dict, geometry: dict, *, max_pages: int = 20) -> dict:
    violations = geometry.get('violations')
    if geometry.get('pass') is not False or not isinstance(violations, list) or not violations:
        raise ValueError('A failing browser report with clipping evidence is required')
    if any(v.get('type') != 'content_clipped' for v in violations):
        raise ValueError('Only content clipping can be repaired by pagination')
    slides = brief['narrative']['slides']
    pages = {v.get('slide_index') for v in violations}
    if any(type(i) is not int or not 1 <= i <= len(slides) for i in pages):
        raise ValueError('Invalid browser slide index')
    if len(slides) + len(pages) > max_pages:
        raise ValueError('Pagination would exceed the original page limit')
    for i in pages:
        slide = slides[i - 1]
        facts = slide.get('supporting_facts')
        if slide.get('role') in {'cover', 'closing', 'cta_close'}:
            raise ValueError('Cover/closing need replanning, not automatic splitting')
        if not isinstance(facts, list) or len(facts) < 2 or any(not isinstance(f, str) for f in facts):
            raise ValueError('At least two whole supporting facts are required')

    result = copy.deepcopy(brief)
    output = []
    for i, original in enumerate(result['narrative']['slides'], 1):
        if i not in pages:
            output.append(original)
            continue
        midpoint = (len(original['supporting_facts']) + 1) // 2
        following = copy.deepcopy(original)
        following['supporting_facts'] = original['supporting_facts'][midpoint:]
        original['supporting_facts'] = original['supporting_facts'][:midpoint]
        following.pop('numeric_facts', None)  # Original numbers stay on the first page; an empty array is invalid in the schema.
        output.extend([original, following])
    for i, slide in enumerate(output, 1):
        slide['slide_number'] = i
    result['narrative']['slides'] = output
    result['narrative']['page_roles'] = [s['role'] for s in output]
    result['deck']['page_count'] = len(output)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--brief', type=Path, required=True)
    parser.add_argument('--geometry', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = paginate_clipped_brief(json.loads(args.brief.read_text()), json.loads(args.geometry.read_text()))
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    args.output.chmod(0o600)
    print(json.dumps({'pageCount': result['deck']['page_count']}))


if __name__ == '__main__':
    main()
