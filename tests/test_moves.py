import math

import pytest

from videostudio import drawing, motion, move_clips, storyboard

LEG = 0.55  # a drawn character's hips, in the scene


def board(*cast):
    return {"shots": [{"id": "one", "scene": "bright-studio", "seconds": 4, "cast": list(cast)}]}


def walk(start=(-1.0, 0.0), to=(1.0, 0.0), turn=0.0, seconds=6.0):
    return motion.plan(motion.load("walk"), seconds, start, to, turn, LEG)


def test_every_move_has_its_clips_and_says_what_it_does():
    assert not move_clips.missing()
    for name in motion.names():
        move = motion.load(name)
        assert move["name"] and move["about"]
        if move.get("travel"):
            assert move["parts"][0]["clip"]["speed"] > 0.3


def test_clips_turn_the_same_bones_on_every_frame():
    for name in motion.names():
        for part in motion.load(name)["parts"]:
            data = part["clip"]
            frames = len(data["hips"])
            assert {len(turns) for turns in data["turns"].values()} == {frames}
            assert {len(data["feet"][s]) for s in "lr"} == {frames}
            assert set(data["rest"]) == set(data["turns"])


def test_a_walk_goes_at_its_clips_pace_and_stops_where_it_was_sent():
    laid = walk()
    clip = motion.load("walk")["parts"][0]["clip"]
    cycle = len(clip["hips"]) / clip["fps"]  # one step with each foot
    assert motion.sample(laid, cycle)["at"][0] == pytest.approx(-1.0 + clip["speed"] * LEG * cycle, abs=1e-3)
    assert motion.sample(laid, laid["path"]["seconds"])["at"] == pytest.approx((1.0, 0.0))
    assert motion.sample(laid, 5.9)["at"] == pytest.approx((1.0, 0.0))


def test_a_walk_faces_where_it_goes_then_turns_back_to_the_camera():
    laid = walk()
    assert motion.sample(laid, 0)["heading"] == pytest.approx(0)
    assert motion.sample(laid, 1.0)["heading"] == pytest.approx(90)  # facing +x: to the right
    assert motion.sample(laid, laid["path"]["seconds"] + 1)["heading"] == pytest.approx(0)
    assert motion.sample(walk(to=(-3.0, 0.0)), 1.0)["heading"] == pytest.approx(-90)


def test_a_planted_foot_stays_put_while_the_body_walks_over_it():
    laid = walk(seconds=6.0)
    fps, heading = 30, math.radians(90)

    def foot(frame):
        pose = motion.sample(laid, frame / fps)
        x, y, z = pose["feet"]["l"]
        # Turned to face +x, the character's own -y is the scene's +x.
        return pose["at"][0] - y * LEG * math.sin(heading) + x * 0, z

    steps = [foot(f) for f in range(15, 60)]
    planted = [x for x, z in steps if z < 0.02]
    assert planted
    runs, run = [], [planted[0]]
    for a, b in zip(planted, planted[1:], strict=False):
        if abs(b - a) > 0.05:
            runs.append(run)
            run = []
        run.append(b)
    runs.append(run)
    for run in runs:
        assert max(run) - min(run) < 0.03  # scene units: under 3 cm of slide on a drawn character


def test_a_jump_flies_as_high_as_gravity_allows_for_its_time_in_the_air():
    laid = motion.plan(motion.load("jump"), 3.0, (0, 0), None, 0, LEG)
    assert len(laid["air"]) == 1
    up, down = laid["air"][0]
    assert 0.3 < down - up < 0.8
    peak = motion.sample(laid, (up + down) / 2)["lift"]
    assert peak == pytest.approx(motion.GRAVITY * (down - up) ** 2 / 8 / motion.SOURCE_LEG * LEG, rel=0.01)
    assert motion.sample(laid, 0)["lift"] == 0
    assert motion.sample(laid, 2.9)["lift"] == 0


def test_clips_give_way_smoothly():
    laid = motion.plan(motion.load("jump"), 3.0, (0, 0), None, 0, LEG)
    starts = [s["start"] for s in laid["segments"][1:]]
    for at in starts:
        before, after = motion.sample(laid, at - 1 / 60), motion.sample(laid, at + 1 / 60)
        assert max(abs(a - b) for a, b in zip(before["hips"], after["hips"], strict=True)) < 0.05


def test_turns_mix_the_short_way_round():
    quarter = (math.cos(math.pi / 4), 0, 0, math.sin(math.pi / 4))
    half = motion.mix_turns((1, 0, 0, 0), quarter, 0.5)
    assert half == pytest.approx((math.cos(math.pi / 8), 0, 0, math.sin(math.pi / 8)))
    flipped = tuple(-x for x in quarter)
    assert motion.mix_turns((1, 0, 0, 0), flipped, 0.5) == pytest.approx(half)


@pytest.mark.parametrize(
    "member, says",
    [
        ({"character": "milo", "action": "walk"}, "say where to"),
        ({"character": "milo", "action": "jump", "to": [1, 0]}, "only a move that goes somewhere"),
        ({"character": "milo", "to": [1, 0]}, "only a move that goes somewhere"),
        ({"character": "milo", "action": "walk", "to": [1]}, "two numbers"),
        ({"character": "milo", "action": "walk", "to": ["a", 0]}, "two numbers"),
        ({"character": "milo", "position": [0, 0, 0]}, "two numbers"),
    ],
)
def test_where_a_move_goes_is_checked(member, says):
    with pytest.raises(storyboard.StoryboardError, match=says):
        storyboard.parse(board(member))


def test_a_shot_carries_its_move_to_blender(tmp_path):
    plan = storyboard.parse(board({"character": "milo", "action": "walk", "to": [1, 0]}, {"character": "nova"}))
    job = drawing.shot_job(plan.shots[0], tmp_path, plan)
    walking, standing = job["cast"]
    assert walking["move"]["name"] == "Walk" and walking["to"] == [1, 0]
    assert "move" not in standing
