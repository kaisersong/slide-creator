import copy
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
from paginate_brief import paginate_clipped_brief


def brief(count=18):
    slides = [{'slide_number': i, 'role': 'evidence', 'title': f'第{i}条结论',
               'key_point': '数字仅为内部测算，批准前不能承诺', 'explanation': '完整上下文',
               'supporting_facts': [f'第{i}页原始事实{j}' for j in range(10)],
               'numeric_facts': ['300人，审批前仅作测算']} for i in range(1, count+1)]
    slides[-1]['role'] = 'closing'
    return {'deck': {'page_count': count}, 'narrative': {'slides': slides, 'page_roles': [s['role'] for s in slides]}}


def report(*pages):
    return {'pass': False, 'violations': [{'type': 'content_clipped', 'slide_index': p} for p in pages]}


def test_split_retains_whole_facts_context_and_sequence_without_mutating_source():
    source = brief()
    original = copy.deepcopy(source)
    result = paginate_clipped_brief(source, report(3, 13, 3), max_pages=20)
    assert source == original
    assert result['deck']['page_count'] == 20
    assert [s['slide_number'] for s in result['narrative']['slides']] == list(range(1, 21))
    assert result['narrative']['page_roles'] == [s['role'] for s in result['narrative']['slides']]
    assert result['narrative']['slides'][-1]['role'] == 'closing'
    for page in original['narrative']['slides']:
        pieces = [s for s in result['narrative']['slides'] if s['title'] == page['title']]
        assert [x for s in pieces for x in s['supporting_facts']] == page['supporting_facts']
        assert pieces[0]['numeric_facts'] == page['numeric_facts']
        assert all(s['key_point'] == page['key_point'] and s['explanation'] == page['explanation'] for s in pieces)


@pytest.mark.parametrize('source,geometry', [
    (brief(20), report(3)),
    (brief(), {'pass': False, 'violations': [{'type': 'title_overlap', 'slide_index': 3}]}),
    (brief(), report(999)),
    (brief(), {'pass': True, 'violations': []}),
])
def test_rejects_unrepairable_or_unrelated_failures(source, geometry):
    with pytest.raises(ValueError):
        paginate_clipped_brief(source, geometry, max_pages=20)


def test_does_not_split_closing_into_multiple_closing_pages():
    with pytest.raises(ValueError, match='Cover/closing'):
        paginate_clipped_brief(brief(), report(18))


def test_paginated_brief_is_accepted_by_actual_production_renderer():
    from low_context import render_from_brief
    root = Path(__file__).resolve().parent.parent
    data = json.loads((root / 'references/brief-template.json').read_text())
    data['style']['preset'] = 'Aurora Mesh'
    data['deck']['deck_type'] = 'user-content'
    slide = data['narrative']['slides'][3]
    slide['supporting_facts'] = ['源事实甲：保留部署条件', '源事实乙：保留拒绝条件']
    slide['numeric_facts'] = ['300人仅作内部测算']
    result = paginate_clipped_brief(data, report(4))
    html, _, _ = render_from_brief(result)
    assert '源事实甲：保留部署条件' in html and '源事实乙：保留拒绝条件' in html
