from scripts.refresh_streak import longest_streak


def test_a_missed_day_starts_the_count_again():
    days = ["2026-12-30", "2026-12-31", "2027-01-01", "2027-01-03", "2027-01-03", "2027-01-04"]
    assert longest_streak(days) == days[:3]
    assert longest_streak([]) == []
