from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
from low_context import render_from_brief
from validate_html import validate


def brief():
    data = json.loads((ROOT / 'references/brief-template.json').read_text())
    data['deck']['deck_type'] = 'user-content'
    data['style']['preset'] = 'Aurora Mesh'
    data['title'] = '可靠交付由验证门禁保障'
    data['content']['must_include'] = ['每页的第八条来源事实也必须进入可见内容']
    data['content']['global_facts'] = ['这是测试输入的事实，不是演示模板文案']
    for i, slide in enumerate(data['narrative']['slides'], 1):
        slide['title'] = f'第{i}项业务决策必须保留证据'
        slide['key_point'] = f'本页业务内容来自第{i}组输入材料'
        slide['claim'] = slide['title']
        slide['explanation'] = slide['key_point']
        slide['supporting_facts'] = [f'第{i}页来源事实{j}：必须完整显示并保留上下文' for j in range(1, 9)]
        slide['numeric_facts'] = [f'预算{i * 137}万元，必须与本页责任范围一起展示']
    return data


def test_all_user_facts_reach_actual_visible_slide_dom(tmp_path):
    data = brief()
    html, packet, _ = render_from_brief(data)
    soup = BeautifulSoup(html, 'html.parser')
    slides = soup.select('.slide')
    assert len(slides) == len(data['narrative']['slides'])
    for spec, slide in zip(data['narrative']['slides'], slides):
        text = slide.get_text(' ', strip=True)
        for fact in [spec['key_point'], *spec['supporting_facts'], *spec['numeric_facts']]:
            assert fact in text, f'missing actual rendered fact: {fact}'
        assert not slide.select('.profile-template-source')
    for forbidden in ['clawhub install', '/slide-creator --plan', '预设风格', '开源 · Claude Code', '3min', '100%']:
        assert forbidden not in ' '.join(node.get_text(' ', strip=True) for node in slides)
    path = tmp_path / 'deck.html'
    path.write_text(html)
    assert validate(path, strict=True)
    assert packet['canonical_preset'] == 'Aurora Mesh'


def test_html_like_facts_are_text_not_elements():
    data = brief()
    data['narrative']['slides'][2]['supporting_facts'][7] = '<script>steal()</script> & source evidence'
    html, _, _ = render_from_brief(data)
    soup = BeautifulSoup(html, 'html.parser')
    slide = soup.select('.slide')[2]
    assert not slide.find('script')
    assert '<script>steal()</script> & source evidence' in slide.get_text(' ', strip=True)


def test_product_demo_keeps_existing_projection():
    data = copy.deepcopy(brief())
    data['deck']['deck_type'] = 'product-demo'
    html, _, _ = render_from_brief(data)
    soup = BeautifulSoup(html, 'html.parser')
    assert soup.select('.profile-template-source')


def test_new_content_branch_keeps_real_style_components_and_layout_variety():
    html, _, _ = render_from_brief(brief())
    soup = BeautifulSoup(html, 'html.parser')
    assert soup.select('.aurora-title')
    assert soup.select('.aurora-card')
    assert soup.select('.aurora-content')
    assert len({slide.get('data-visual-signature') for slide in soup.select('.slide')}) >= 3


def test_three_adjacent_flow_requests_have_actual_layout_variety(tmp_path):
    data = brief()
    for slide in data['narrative']['slides'][1:4]:
        slide['preferred_layout_family'] = 'flow'
    html, _, _ = render_from_brief(data)
    path = tmp_path / 'flow.html'
    path.write_text(html)
    assert validate(path, strict=True)
    soup = BeautifulSoup(html, 'html.parser')
    assert soup.select('.aurora-user-evidence-trio .aurora-user-facts')


def test_distinct_actual_layouts_are_not_collapsed_by_rare_title_size_class(tmp_path):
    data = brief()
    for slide in data['narrative']['slides'][1:4]:
        slide['title'] = '建设流程和治理证据必须共同保障可靠交付与产品统一主线'
        slide['preferred_layout_family'] = 'flow'
    html, _, _ = render_from_brief(data)
    path = tmp_path / 'rare-title-class.html'
    path.write_text(html)
    assert validate(path, strict=True)


def test_strict_still_rejects_three_same_actual_layouts_despite_fake_signatures(tmp_path):
    html, _, _ = render_from_brief(brief())
    soup = BeautifulSoup(html, 'html.parser')
    for i, slide in enumerate(soup.select('.slide')[1:4]):
        slide['class'] = [c for c in slide['class'] if not c.startswith('aurora-user-') or c == 'aurora-user-slide'] + ['aurora-user-flow']
        slide['data-visual-signature'] = f'unique-marker-{i}'
    path = tmp_path / 'fake-variety.html'
    path.write_text(str(soup))
    assert not validate(path, strict=True)


def test_long_mixed_titles_keep_words_and_pass_actual_title_gate(tmp_path):
    data = brief()
    titles = [
        '需求、兼容、立项、交付与扩展六类机制均写入触发 Owner 和否决动作',
        '11→8→2 与 990万+ 证明平台值得受控产品化，而不是开放任意定制',
        '四项标准产品闭环建设、数据、运行与治理，Owner 边界不可突破',
    ]
    for slide, title in zip(data['narrative']['slides'][1:], titles):
        slide['title'] = title
    html, _, _ = render_from_brief(data)
    path = tmp_path / 'mixed-title.html'
    path.write_text(html)
    assert validate(path, strict=True)
    soup = BeautifulSoup(html, 'html.parser')
    for slide, original in zip(soup.select('.slide')[1:], titles):
        assert ''.join(slide.select_one('.aurora-title').stripped_strings).replace(' ', '') == original.replace(' ', '')


def test_dense_facts_and_numbers_are_visible_in_real_browser():
    from browser_geometry_qa import analyze_browser_geometry_html

    data = brief()
    slide = data['narrative']['slides'][3]
    slide['title'] = '所有报价数字都须保留审批状态和条件，禁止先承诺后补审批'
    slide['preferred_layout_family'] = 'evidence'
    slide['supporting_facts'] = [
        f'第{n}条来源事实：范围与交付条件均须完成书面核验，未审批前不能对外承诺；数字仅用于内部测算。'
        for n in range(1, 9)
    ]
    slide['numeric_facts'] = [f'{n * 137}万元/年，内部测算' for n in range(1, 11)]
    html, _, _ = render_from_brief(data)
    report = analyze_browser_geometry_html(
        html, preset='Aurora Mesh', stable_runs=1,
        viewports=[{'width': 1280, 'height': 720}, {'width': 1600, 'height': 900}],
        modes=('window', 'present'),
    )
    assert report['pass'], report['hard_failures']
    # An existing DOM string is not enough: require actual measured visibility.
    measured = [m for m in report['measurements'] if m['slide_index'] == 4]
    for fact in [*slide['supporting_facts'], *slide['numeric_facts']]:
        assert any(fact in m['text'] and m['visible'] for m in measured), fact


def test_ten_long_facts_fit_without_deleting_text_or_lowering_font():
    from browser_geometry_qa import analyze_browser_geometry_html
    data = brief()
    slide = data['narrative']['slides'][3]
    slide['title'] = '六项责任落位必须绑定准入权限，实施与经营职责不能互相替代'
    slide['supporting_facts'] = [f'第{n}项职责：' + '源事实必须保留审批条件与责任边界，交付变化必须重新核验。' * 3 for n in range(10)]
    slide.pop('numeric_facts', None)
    html, _, _ = render_from_brief(data)
    report = analyze_browser_geometry_html(html, preset='Aurora Mesh', stable_runs=1,
        viewports=[{'width': 1280, 'height': 720}, {'width': 1600, 'height': 900}], modes=('window', 'present'))
    assert report['pass'], report['hard_failures']
    measured = [m for m in report['measurements'] if m['slide_index'] == 4 and 'aurora-user-fact' in m['classes'] and m['mode'] == 'window']
    assert measured and min(m['font_size'] for m in measured) >= 14
    for fact in slide['supporting_facts']:
        assert any(fact in m['text'] and m['visible'] for m in measured)


def test_high_density_uneven_rows_remain_visible_at_readable_font():
    from browser_geometry_qa import analyze_browser_geometry_html
    data = brief()
    data['style']['visual_density'] = 'high'
    slide = data['narrative']['slides'][3]
    slide['title'] = '完整规则与责任边界共同进入可见正文'
    slide['supporting_facts'] = [
        (f'第{n}条完整规则：' + '交付前须核验审批条件与主体责任，未经签字不得启动。' * 7)
        if n % 2 else f'第{n}条：禁止未经审批的承诺。' for n in range(1, 11)
    ]
    slide.pop('numeric_facts', None)
    html, _, _ = render_from_brief(data)
    report = analyze_browser_geometry_html(html, preset='Aurora Mesh', stable_runs=1,
        viewports=[{'width': 1280, 'height': 720}, {'width': 1600, 'height': 900}], modes=('window', 'present'))
    assert report['pass'], report['hard_failures']
    measured = [m for m in report['measurements'] if m['slide_index'] == 4 and 'aurora-user-fact' in m['classes']]
    assert min(m['font_size'] for m in measured) >= 14
    for fact in slide['supporting_facts']:
        assert any(fact in m['text'] and m['visible'] for m in measured)


def test_source_dense_sixth_page_uses_full_width_instead_of_demo_id_css():
    from browser_geometry_qa import analyze_browser_geometry_html
    data = brief()
    data['style']['visual_density'] = 'high'
    data['narrative']['slides'][5]['supporting_facts'] = [
        f'第{n}条完整规则：' + '责任人与审批条件必须保留，未通过审查不得交付。' * 4 for n in range(10)
    ]
    data['narrative']['slides'][5].pop('numeric_facts', None)
    html, _, _ = render_from_brief(data)
    report = analyze_browser_geometry_html(html, preset='Aurora Mesh', stable_runs=1,
        viewports=[{'width':1600,'height':900}], modes=('window',))
    assert report['pass'], report['hard_failures']
    cards = [m for m in report['measurements'] if m['slide_index']==6 and 'aurora-user-fact' in m['classes']]
    assert cards and min(m['rect']['width'] for m in cards) > 500
