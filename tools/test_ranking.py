# -*- coding: utf-8 -*-
"""python3 -m unittest discover -s tools"""
import unittest
from datetime import date, datetime, timedelta

from astro import JST, moon_sign_change, positions
from build_ranking import SIGNS, body, comments, lucky_colors, ranking


class RankingTest(unittest.TestCase):
    def test_two_years(self):
        before = {}
        for k in range(730):
            d = date(2027, 1, 1) + timedelta(days=k)
            rows, _ = ranking(d)
            order = [r["sign"] for r in rows]
            self.assertEqual(sorted(order), list(range(12)))
            texts = comments(rows, d)
            self.assertEqual(len({s for _, s in texts}), 12)
            self.assertNotIn("", [s for _, s in texts])
            self.assertEqual(len({c[0] for _, c in lucky_colors(rows, d)}), 12)
            now = dict(zip(order, (m for m, _ in texts)))
            self.assertFalse([s for s in now if now[s] == before.get(s)])
            before = now

    def test_known_moon_and_sun(self):
        # JPL Horizons と照合済みの日。月は12/31正午にてんびん座、太陽はやぎ座。
        p = positions(datetime(2026, 12, 31, 12, tzinfo=JST))
        self.assertEqual((int(p["月"] // 30), int(p["太陽"] // 30)), (6, 9))
        t = moon_sign_change(datetime(2026, 12, 31, 12, tzinfo=JST))
        self.assertEqual((t.day, t.hour), (1, 19))

    def test_links_exist(self):
        from build_ranking import ROOT
        self.assertTrue(all((ROOT / f"seiza/{s[3]}.html").exists() for s in SIGNS))
        self.assertEqual(body(date(2027, 1, 10)).count("rank-card"), 12)


if __name__ == "__main__":
    unittest.main()
