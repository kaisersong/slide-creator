"""Extract all source text blocks and every table data row without model selection."""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path
from bs4 import BeautifulSoup, NavigableString


def extract_source_facts(html: str) -> dict:
    soup = BeautifulSoup(html, 'html.parser')
    for node in soup.select('script, style, .callout-icon'):
        node.decompose()
    facts = []
    tables = 0
    rows = 0

    def add(text, chapter, kind, **metadata):
        text = re.sub(r'\s+', ' ', text).strip()
        if not text:
            return
        # Only plain prose may split at complete sentence boundaries; never clip a row.
        pieces = re.split(r'(?<=[。！？；])', text) if kind == 'prose' and len(text) > 300 else [text]
        for piece in pieces:
            if piece.strip():
                facts.append({'id': f'f{len(facts)+1:03d}', 'chapter': chapter, 'kind': kind, 'text': piece.strip(), **metadata})

    def walk(node, chapter):
        nonlocal tables, rows
        if isinstance(node, NavigableString):
            add(str(node), chapter, 'prose')
            return
        if node.name == 'table':
            tables += 1
            all_rows = [[cell.get_text(' ', strip=True) for cell in row.find_all(['th','td'])] for row in node.find_all('tr')]
            if not all_rows:
                return
            header = all_rows[0]
            for index, row in enumerate(all_rows[1:], 1):
                text = '；'.join(f'{header[i] if i < len(header) else "字段"}：{value}' for i, value in enumerate(row))
                rows += 1
                add(text, chapter, 'table-row', table_id=f't{tables:02d}', row=index)
            return
        if node.name in {'p','li','h1','h2','h3','h4','svg'} or not node.find(['p','li','table','h1','h2','h3','h4']):
            add(node.get_text(' ', strip=True), chapter, 'prose')
            return
        for child in node.children:
            walk(child, chapter)

    sections = soup.select('section')
    for i, section in enumerate(sections, 1):
        for child in section.children:
            walk(child, f's{i:02d}')
    if not sections or not facts:
        raise ValueError('No structural source facts')
    return {'facts': facts, 'tableCount': tables, 'tableRows': rows}


if __name__ == '__main__':
    print(json.dumps(extract_source_facts(Path(sys.argv[1]).read_text()), ensure_ascii=False))
