import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
from extract_source_facts import extract_source_facts


def test_source_rows_bind_headers_conditions_and_owner_without_css_or_skipping():
    html = '''<html><body><style>CSS secrets</style><section><h1>封面</h1><p>仅作讨论，不构成报价</p></section>
    <section><h2>责任机制</h2><p>先签字。再部署，禁止补票。</p>
    <table><tr><th>主体</th><th>Owner</th><th>边界</th></tr><tr><td>项目</td><td>甲</td><td>不通过不得启动</td></tr>
    <tr><td>交付</td><td>乙</td><td>成本变化须重审</td></tr></table><div><span>6</span><span>人天/客户</span></div></section></body></html>'''
    result = extract_source_facts(html)
    assert result['tableCount'] == 1 and result['tableRows'] == 2
    texts = [f['text'] for f in result['facts']]
    assert any('主体：项目' in t and 'Owner：甲' in t and '不通过不得启动' in t for t in texts)
    assert any('主体：交付' in t and 'Owner：乙' in t and '成本变化须重审' in t for t in texts)
    assert '6 人天/客户' in texts
    assert any('禁止补票' in t for t in texts)
    assert 'CSS secrets' not in ' '.join(texts)
    assert len({f['id'] for f in result['facts']}) == len(texts)


def test_decorative_callout_icon_is_not_an_empty_content_card():
    html = '<section><h2>审批门禁</h2><div><span class="callout-icon">!</span><p>未签字不得部署</p></div></section>'
    texts = [f['text'] for f in extract_source_facts(html)['facts']]
    assert '!' not in texts and '未签字不得部署' in texts
