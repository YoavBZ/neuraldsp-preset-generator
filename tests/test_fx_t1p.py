"""T1's arm P (`learn/fx_t1p.py`): the seeded draw."""


from learn import fx_t1p as P


def test_the_draw_is_seeded_and_keeps_t1s_order():
    items = [{"i": 800000 + j} for j in range(134)]
    a = P.draw(items)
    assert len(a) == P.N_ITEMS and a == P.draw(items)
    assert [x["i"] for x in a] == sorted(x["i"] for x in a)
