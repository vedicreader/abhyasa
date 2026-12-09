"""The passage judge of a walk: one model call picks a passage for each idea that has candidates.

A reply that leaves out an idea, or names a bad number, must cost only that idea its judged passage,
not every idea of the walk. On 2026-12-09 an 11-idea walk lost all its judged passages to one short list.
"""
import json
from fastcore.basics import AttrDict
import abhyasa.path as P


class Lr:
    def concept(self, slug): return AttrDict(name=slug.title(), statement=f'{slug} is an idea', slug=slug)


def cand(slug, n): return dict(title=f'{slug} book', text=f'{slug} passage {n}', src='vault:x', ref=f'{slug}#{n}')


def run(monkeypatch, cands, reply):
    sent = []
    monkeypatch.setattr(P, '_read_candidates', lambda lr, c, sources, roots: cands[c.slug])
    monkeypatch.setattr(P, '_topic_read', lambda c, *a, **k: dict(word=c.slug))
    def ask(prompt, sp=''):
        sent.append(prompt)
        return json.dumps(reply)
    steps = [dict(slug=s) for s in cands]
    return P._walk_reads(Lr(), ask, steps, None, None, ()), sent


def test_each_idea_keeps_its_own_judgement_when_the_reply_is_partial(monkeypatch):
    cands = {'rashi': [cand('rashi', 1), cand('rashi', 2)], 'graha': [], 'bhava': [cand('bhava', 1)], 'lagna': [cand('lagna', 1)]}
    got, sent = run(monkeypatch, cands, {'choices': {'1': 2, '3': None, '4': 9}})
    assert got == [cands['rashi'][1], dict(word='graha'), None, dict(word='lagna')], got
    assert len(sent) == 1 and '"idea": 1' in sent[0] and 'Graha' not in sent[0], 'an idea with no candidate was sent to the judge'


def test_a_list_reply_in_the_order_of_the_ideas_sent_still_counts(monkeypatch):
    cands = {'rashi': [cand('rashi', 1)], 'graha': [], 'bhava': [cand('bhava', 1)]}
    got, _ = run(monkeypatch, cands, {'choices': [1, None]})
    assert got == [cands['rashi'][0], dict(word='graha'), None], got


def test_a_reply_that_is_not_json_falls_back_to_words_for_every_idea(monkeypatch):
    cands = {'rashi': [cand('rashi', 1)], 'bhava': [cand('bhava', 1)]}
    got, _ = run(monkeypatch, cands, 'not an object')
    assert got == [dict(word='rashi'), dict(word='bhava')], got
