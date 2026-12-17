"""One offline vocabulary for topic lookup, drawing briefs, and recognition checks."""
from functools import cache
import json
from pathlib import Path
import re

CARDS = Path(__file__).resolve().parents[1]/'references'/'subjects.json'


@cache
def subjects():
    return json.loads(CARDS.read_bytes())


@cache
def lookup():
    names = {}
    for name, card in subjects().items():
        for term in [name, *card['aliases']]:
            word = term.strip().casefold()
            if not word or word in names:
                raise ValueError('重复或空白的题材名称 ' + term)
            names[word] = name
    return names


def subject_card(term):
    name = lookup().get(term.strip().casefold())
    return {'name':name, **subjects()[name]} if name else None


def term_pattern(word):
    # Single Han aliases such as 马 should not become a match inside unrelated compounds.
    if word == '蝴蝶':
        return r'蝴蝶(?!结)'
    if word in ('胡桃','核桃'):
        return word + r'(?!木)'
    if word == 'walnut':
        return r'(?<![a-z0-9_])walnut(?![a-z0-9_]|[ -]+wood\b)'
    if word == '手柄':
        return r'手柄(?!的)'
    if len(word) == 1 and not word.isascii():
        left = r'(?<![\u3400-\u9fff])|(?<=[和与或及的只匹头个条群画])'
        right = r'(?![\u3400-\u9fff])|(?=[和与或及的在上])|(?=造型|图标|像素画)'
        return '(?:' + left + ')' + re.escape(word) + '(?:' + right + ')'
    left = r'(?<![a-z0-9_])' if word[0].isascii() else ''
    right = r'(?![a-z0-9_])' if word[-1].isascii() else ''
    return left + re.escape(word) + right


@cache
def matcher():
    # English names may touch Han characters, but never match inside other words or file IDs.
    return re.compile('|'.join(term_pattern(word) for word in sorted(lookup(), key=len, reverse=True)))


def matches(text):
    """Find complete names in an already case-folded brief, longer names first at each position."""
    for match in matcher().finditer(text):
        name = lookup()[match.group()]
        yield match.start(), match.end(), name, subjects()[name]


@cache
def scenes():
    return {name: words.split() for name, words in
            json.loads(CARDS.with_name('scenes.json').read_bytes()).items()}


def coverage(terms):
    """Audit complete names only. A partial match in a drawing brief is not coverage."""
    words = {}
    for term in terms:
        if term.strip():
            words.setdefault(term.strip().casefold(), term.strip())
    if not words:
        raise ValueError('请给出至少一个非空题材')
    names = lookup()
    found = {term: names[key] for key, term in words.items() if key in names}
    return {'查词数': len(words), '命中词数': len(found), '不同题材数': len(set(found.values())),
            '正名与别名': found, '待补': [term for term in words.values() if term not in found]}


def scene_coverage():
    summary = coverage(word for group in scenes().values() for word in group)
    del summary['正名与别名']
    summary['场景'] = {}
    for name, words in scenes().items():
        row = coverage(words)
        del row['正名与别名']
        summary['场景'][name] = row
    return summary


def contrast(terms):
    choices = {}
    for term in terms:
        card = subject_card(term)
        if not card:
            raise ValueError('未找到题材 ' + term + '，请用 --subjects 查正式名称')
        choices[card['name']] = {'辨别':card['cue'], '起稿':card['draw'],
                                '复查':card['keep'], '常见误读':card['reject']}
        if 'study' in card:
            choices[card['name']]['练习稿'] = card['study']
    if not 2 <= len(choices) <= 8:
        raise ValueError('请选 2 至 8 种不同题材，同一物品的别名只计一次')
    return choices
