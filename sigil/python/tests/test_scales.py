"""Scales: where each carries a value, the ticks it answers and how it writes them."""

import datetime
import math

import pytest

from sigil import color, scales


def test_a_scale_carries_the_ends_of_its_domain_to_the_ends_of_its_range_and_back():
    cases = [
        (scales.linear((20, 100), (52, 530)), 60, 291),
        (scales.linear((0, 80), (365, 32)), 40, 198.5),
        (scales.power((0, 100), (0, 20), exponent=0.5), 25, 10),
        (scales.power((-10, 10), (0, 100)), 0, 50),
        (scales.log((1, 1000), (0, 300)), 10, 100),
        (scales.log((-1000, -1), (0, 300)), -10, 200),
        (scales.symlog((-100, 100), (0, 200), constant=5), 0, 100),
        (scales.time((datetime.date(2026, 1, 1), datetime.date(2026, 1, 3)), (0, 48)),
         datetime.datetime(2026, 1, 2, 12), 36),
    ]
    for scale, value, place in cases:
        assert scale(scale.domain[0]) == pytest.approx(scale.range[0])
        assert scale(scale.domain[1]) == pytest.approx(scale.range[1])
        assert scale(value) == pytest.approx(place)
        back = scale.invert(place)
        assert back == (value if isinstance(value, datetime.datetime) else pytest.approx(value))


def test_a_scale_goes_on_past_its_domain_unless_it_is_clamped():
    assert scales.linear((0, 10), (0, 100))(12) == pytest.approx(120)
    held = scales.linear((0, 10), (0, 100), clamp=True)
    assert (held(12), held(-3), held.invert(400)) == (100, 0, 10)


def test_a_domain_of_one_value_stands_in_the_middle_and_what_has_no_logarithm_nowhere():
    assert scales.linear((5, 5), (0, 100))(5) == 50
    assert math.isnan(scales.log((1, 10))(0)) and math.isnan(scales.log((1, 10))(-3))
    with pytest.raises(ValueError, match="does not touch"):
        scales.log((0, 10))


def test_a_domain_is_data_of_any_size_and_what_is_no_number_is_refused():
    assert scales.linear((0, 8e9), (0, 2))(4e9) == 1
    for ends in (("a", "b"), (0, math.inf), (0, None)):
        with pytest.raises(TypeError, match="'domain' takes two finite numbers"):
            scales.linear(ends)


def test_a_range_may_be_two_colours_or_two_places():
    heat = scales.linear((0, 100), ("#000000", "#ffffff"))
    assert heat(25) == color.mix("#000000", "#ffffff", 0.25)
    assert heat(180) == color.mix("#000000", "#ffffff", 1)
    assert scales.linear((0, 2), ((0, 10), (4, 20)))(1) == (2, 15)


def test_ticks_are_round_numbers_inside_the_domain_in_the_order_it_runs():
    cases = [
        ((0, 80), 5, [0, 20, 40, 60, 80]),
        ((80, 0), 5, [80, 60, 40, 20, 0]),
        ((0.13, 0.67), 5, [0.2, 0.3, 0.4, 0.5, 0.6]),
        ((-1, 1), 2, [-1, 0, 1]),
        ((0, 1), 10, [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1]),
        ((1.2, 1.8), 1, [1.5]),
        ((0, 440000), 4, [0, 100000, 200000, 300000, 400000]),
        ((3, 3), 5, [3]),
        ((0, 10), 0, []),
    ]
    assert [scales.linear(domain).ticks(count) for domain, count, _ in cases] == [found for _, _, found in cases]


def test_a_nice_domain_begins_and_ends_on_a_tick():
    assert scales.linear((0.201, 0.996), nice=True).domain == (0.2, 1)
    assert scales.linear((98, 3), nice=5).domain == (100, 0)
    assert scales.log((3, 4200), nice=True).domain == (1, 10000)
    assert scales.time((datetime.datetime(2026, 3, 4, 7), datetime.datetime(2026, 11, 2)), nice=True).domain == (
        datetime.datetime(2026, 3, 1), datetime.datetime(2026, 12, 1))


def test_a_log_scale_ticks_every_multiple_and_writes_the_powers_where_there_is_no_room_for_more():
    scale = scales.log((1, 1000))
    ticks = scale.ticks(5)
    assert ticks[:3] == [1, 2, 3] and ticks[-2:] == [900, 1000] and len(ticks) == 28
    write = scale.tick_format(5)
    assert [write(each) for each in ticks if write(each)] == ["1", "10", "100", "1000"]
    assert scales.log((1e-3, 1e6)).ticks(5) == pytest.approx([1e-2, 1, 1e2, 1e4, 1e6])
    assert scales.log((20, 50)).ticks(6) == [20, 30, 40, 50]
    assert scales.log((20, 50)).ticks(20) == list(range(20, 51, 2))


def test_a_tick_is_written_with_the_digits_the_ticks_need_or_as_its_format_says():
    linear = scales.linear
    cases = [
        (linear((0, 1)), 2, None, ["0.0", "0.5", "1.0"]),
        (linear((-1, 1)), 2, None, ["\N{MINUS SIGN}1", "0", "1"]),
        (linear((1900, 2000)), 2, None, ["1900", "1950", "2000"]),
        (linear((0, 20000)), 2, None, ["0", "10,000", "20,000"]),
        (linear((0, 1)), 2, ".0%", ["0%", "50%", "100%"]),
        (linear((0, 80)), 2, "{:g} cm", ["0 cm", "50 cm"]),
        (linear((0, 80)), 2, lambda value: f"<{value:.0f}>", ["<0>", "<50>"]),
        (scales.time((0, 120)), 4, None, ["0:00", "0:30", "1:00", "1:30", "2:00"]),
        (scales.time((datetime.date(2025, 11, 1), datetime.date(2026, 2, 1))), 3, None,
         ["Nov", "Dec", "2026", "Feb"]),
        (scales.time((datetime.datetime(2026, 1, 1, 9), datetime.datetime(2026, 1, 1, 10))), 2, "%H.%M",
         ["09.00", "09.30", "10.00"]),
        (scales.band("abc"), 9, None, ["a", "b", "c"]),
    ]
    for scale, count, form, written in cases:
        write = scale.tick_format(count, form)
        assert [write(each) for each in scale.ticks(count)] == written


def test_times_are_ticked_on_the_steps_a_clock_and_a_calendar_are_read_by():
    moment = datetime.datetime
    cases = [
        ((moment(2026, 1, 30), moment(2026, 2, 4)), 5, [(1, 30), (1, 31), (2, 1), (2, 2), (2, 3), (2, 4)]),
        ((moment(2026, 1, 28), moment(2026, 2, 5)), 4, [(1, 29), (1, 31), (2, 1), (2, 3), (2, 5)]),
        ((moment(2026, 1, 1), moment(2026, 1, 28)), 4, [(1, 5), (1, 12), (1, 19), (1, 26)]),
        ((moment(2026, 1, 1), moment(2026, 12, 1)), 4, [(1, 1), (4, 1), (7, 1), (10, 1)]),
    ]
    for domain, count, days in cases:
        assert [(each.month, each.day) for each in scales.time(domain).ticks(count)] == days
    decades = scales.time((moment(1981, 1, 1), moment(2020, 1, 1))).ticks(4)
    assert [each.year for each in decades] == [1990, 2000, 2010, 2020]
    assert scales.time((0, 3600)).ticks(4) == [0, 900, 1800, 2700, 3600]
    assert scales.time((0, 1)).ticks(2) == [0, 0.5, 1]


def test_a_band_scale_deals_out_its_range_with_the_gaps_it_states():
    scale = scales.band("abc", (0, 120), padding=0)
    assert ([scale(name) for name in "abc"], scale.bandwidth, scale.step) == ([0, 40, 80], 40, 40)
    assert scale.center("b") == 60
    assert scales.band("abc", (120, 0), padding=0)("a") == 80
    padded = scales.band("ab", (0, 100), padding_inner=0.5, padding_outer=0.25)
    assert ([padded("a"), padded("b")], padded.bandwidth) == ([12.5, 62.5], 25)
    pinned = scales.point("abc", (0, 100), padding=0)
    assert ([pinned(name) for name in "abc"], pinned.bandwidth) == ([0, 50, 100], 0)
    assert (scale.invert(41), scale.invert(-9), scale.invert(500)) == ("b", "a", "c")
    assert scales.band(range(10)).ticks(4) == [0, 3, 6, 9]
    with pytest.raises(ValueError, match="'z' is not among"):
        scale("z")


def test_scales_made_alike_are_equal_and_one_restated_keeps_the_rest():
    for made in (lambda: scales.linear((0, 5), clamp=True), lambda: scales.log((1, 9), base=2), lambda: scales.band("ab")):
        assert made() == made()
        moved = made().restated(range=(0, 40))
        assert moved != made() and moved.restated(range=(0, 1)) == made()
    assert scales.linear((1, 2)) != scales.symlog((1, 2))


def test_a_continuous_scale_takes_an_array():
    numpy = pytest.importorskip("numpy")
    values = numpy.array([2.0, 5.0, 40.0])
    for scale in (scales.linear((0, 10), (0, 100)), scales.linear((0, 10), (0, 100), clamp=True), scales.log((1, 10)),
                  scales.power((0, 10), exponent=0.5), scales.symlog((-10, 10))):
        assert scale(values) == pytest.approx([scale(float(value)) for value in values])


def test_an_extent_passes_over_what_is_no_value():
    assert scales.extent([3, None, math.nan, -2]) == (-2, 3)


def test_a_scale_given_nothing_has_the_domain_and_the_range_the_guide_says():
    for made in (scales.linear(), scales.power(), scales.symlog()):
        assert (made.domain, made.range) == ((0.0, 1.0), (0.0, 1.0))
    assert (scales.log().domain, scales.log().range) == ((1.0, 10.0), (0.0, 1.0))
    with pytest.raises(TypeError):
        scales.time()
