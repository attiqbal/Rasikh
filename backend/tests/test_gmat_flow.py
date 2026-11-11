from app.modules.scoring import gmat_flow as g


def test_bands_step_up_and_down_and_stay_in_range() -> None:
    assert g.band_path([True, True, False, False]) == [4, 5, 6, 5]
    assert g.next_band(7, True) == 7 and g.next_band(1, False) == 1
    assert g.band_path([False] * 10)[-1] == 1


def test_same_answers_always_give_the_same_path() -> None:
    flags = [True, False, True, True, False, False, True]
    assert g.band_path(flags) == g.band_path(list(flags))


def test_section_order_is_a_permutation_of_the_three_sections() -> None:
    assert len(g.SECTION_ORDERS) == 6
    assert g.valid_order(("data_insights", "verbal_reasoning", "quantitative_reasoning"))
    assert not g.valid_order(("data_insights", "data_insights", "verbal_reasoning"))
    assert not g.valid_order(("math", "reading_writing", "data_insights"))


def test_only_three_answers_can_be_changed_and_only_while_review_is_open() -> None:
    orig = {1: "A", 2: "B", 3: "C", 4: "D"}
    cur, used = dict(orig), 0
    for pos, new in ((1, "B"), (2, "C"), (3, "D")):
        r = g.apply_edit(orig, cur, pos, new, used, True)
        assert r.accepted
        cur, used = r.answers, r.edits_used
    assert used == 3
    blocked = g.apply_edit(orig, cur, 4, "A", used, True)
    assert not blocked.accepted and blocked.reason == "edit_limit" and blocked.answers == cur
    assert g.apply_edit(orig, cur, 1, "C", used, True).edits_used == 3  # same question again
    back = g.apply_edit(orig, cur, 1, "A", used, True)  # restoring gives the edit back
    assert back.accepted and back.edits_used == 2
    assert g.apply_edit(orig, cur, 4, "A", 0, False).reason == "review_closed"
    assert g.apply_edit(orig, cur, 9, "A", 0, True).reason == "unknown_question"
