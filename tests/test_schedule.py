from collections import Counter
from hashlib import sha256
from pathlib import Path

import pytest
import yaml

from src import utils

ROOT = Path(__file__).resolve().parents[1]
TASK = yaml.safe_load((ROOT / "config/config.yaml").read_text(encoding="utf8"))["task"]


POOL = utils.load_stimulus_pool(ROOT / "assets/stimuli.csv")


def blocks(n=30):
    return utils.generate_trial_blocks(pool=POOL, block_counts=TASK["block_counts"],
                                       practice_trials=n, seed=TASK["plan_seed"])


def plans():
    practice, scored = blocks()
    return practice + sum(scored, [])


def test_no_repeated_strings():
    assert len(set(p.letter_string.upper() for p in plans())) == 150


def test_lexicality_balance():
    practice, scored = blocks()
    for group in [practice, *scored]:
        assert Counter(p.lexicality for p in group) == {"word": 15, "nonword": 15}
    assert all(p.is_practice for p in practice)
    assert all(not p.is_practice for group in scored for p in group)


def test_inadequate_practice_pool():
    with pytest.raises(ValueError):
        blocks(31)


def test_paired_order():
    fields = ['item_id']
    sequence = "|".join(":".join(p.to_dict()[k] or "-" for k in fields) for p in plans())
    assert sha256(sequence.encode()).hexdigest() == "09370be77e79c8591ee9c54b2a96f5a7f77af53e657cca8a50be403bde00e534"


def test_rt_contrast():
    rows = [
        {'condition': 'high_frequency_word', 'lexicality': 'word', 'is_practice': False, 'correct': True, 'response_rt': 0.25},
        {'condition': 'high_frequency_word', 'lexicality': 'word', 'is_practice': False, 'correct': True, 'response_rt': None},
        {'condition': 'high_frequency_word', 'lexicality': 'word', 'is_practice': True, 'correct': True, 'response_rt': 1},
        {'condition': 'low_frequency_word', 'lexicality': 'word', 'is_practice': False, 'correct': False, 'response_rt': 1},
        {'condition': 'low_frequency_word', 'lexicality': 'word', 'is_practice': False, 'correct': True, 'response_rt': 0.5}
    ]
    summary = utils.summarize_trials(rows)
    assert summary["trials"] == 4
    assert summary["word_frequency_effect"] == pytest.approx(0.25)
