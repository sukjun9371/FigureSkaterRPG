import random
from types import SimpleNamespace

from skaterrpg.career import new_career
from skaterrpg.data_loader import load_rules
from skaterrpg.minigame import AutoExecutor
from skater_fixtures import load_skater


class FakePlan:
    def __init__(self, judgment):
        self.rules = load_rules()
        self.skater = SimpleNamespace(
            competitive_judgment=judgment,
            consistency={"3T": 0, "2T": 100}, combo={"3T": 0, "2T": 100},
        )
        self.parts = [
            SimpleNamespace(code="3Lz", base_value=5.9),
            SimpleNamespace(code="3T", base_value=4.2),
        ]
        self.lower = SimpleNamespace(code="2T", base_value=1.3)

    def preview(self, j, outcome):
        return SimpleNamespace(consistency=0)

    def _lower(self, element):
        return self.lower


def test_competitive_judgment_controls_decision_accuracy_not_risk_preference():
    options = ["go", "double", "skip"]
    high = AutoExecutor(random.Random(0)).decide(options, FakePlan(100), 0, None)
    low = AutoExecutor(random.Random(0)).decide(options, FakePlan(0), 0, None)
    assert high == "double"  # highest expected value for the given mastery
    assert low != "double"   # low judgment is less reliable at identifying it


def test_competitive_judgment_grows_from_competition_experience():
    skater = load_skater()
    skater.age = 15
    career = new_career(skater, load_rules(), random.Random(1), "junior")
    before = career.skater.competitive_judgment
    career.record("event-1", 3, 8, 120.0)
    after_one = career.skater.competitive_judgment
    career.record("event-2", 2, 8, 130.0)
    after_two = career.skater.competitive_judgment
    assert after_one > before
    assert after_two >= after_one
    assert after_two <= 90
