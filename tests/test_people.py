"""Lifelike people: what a character is as a person, and what its model is made of."""

import json
import subprocess

import pytest

from videostudio import drawing, library, people
from videostudio.paths import ROOT, library_names
from videostudio.storyboard import StoryboardError

DESIGNED = [  # made with the library's form: not from a picture or a video, which have models of their own
    n
    for n in library_names("characters")
    if not {"figure", "rigged"} & set(json.loads((ROOT / "library" / "characters" / f"{n}.json").read_text()))
]


@pytest.mark.parametrize("name", DESIGNED)
def test_every_designed_character_is_some_person(name):
    character = drawing.spec("characters", name)
    who = people.described(character)
    assert all(who[key] in allowed for key, allowed in people.CHOICES.items())
    made = people.model(character)
    assert made["skin"].split("_")[0] in ("young", "middleage", "old")
    assert made["eyes"] in people.EYES and abs(sum(made["race"].values()) - 1) < 0.01


def test_a_character_file_says_who_it_is():
    nova = drawing.spec("characters", "nova") | {"person": {"body": "man", "age": "older", "outfit": "suit"}}
    made = people.model(nova)
    assert made["gender"] == 1.0 and made["skin"].startswith("old_") and made["outfit"] == "male_elegantsuit01"
    assert people.model(drawing.spec("characters", "nova"))["outfit"] == "female_casualsuit01"


def test_the_library_refuses_a_person_it_cant_make():
    milo = drawing.spec("characters", "milo")
    with pytest.raises(StoryboardError, match="outfit"):
        library._check_character(milo | {"person": {"outfit": "cape"}})
    with pytest.raises(StoryboardError, match="has body"):
        library._check_character(milo | {"person": {"wings": True}})
    library._check_character(milo | {"person": {"hair": "braid", "features": "asian"}})


def test_the_app_offers_the_same_choices():
    script = (
        "import { PERSON, personOf } from './app/src/features/library/options.js';"
        "const hair = ['short','long','bun','curly','mohawk','none'].map(h => personOf({hair: h}).hair);"
        "console.log(JSON.stringify([PERSON, hair]))"
    )
    shown = subprocess.run(["node", "--input-type=module", "-e", script], cwd=ROOT, capture_output=True, text=True)
    offered, hair = json.loads(shown.stdout)
    assert {key: tuple(k for k, _ in options) for key, _, options in offered} == people.CHOICES
    assert hair == [people.SAME_HAIR[h] for h in ("short", "long", "bun", "curly", "mohawk", "none")]
