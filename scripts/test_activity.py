"""Run with python3 -m unittest discover -s scripts."""
import random
import unittest
from datetime import date, timedelta
from xml.etree import ElementTree

from activity import render, route, streaks


class CalendarTests(unittest.TestCase):
    def test_routes(self):
        rng = random.Random(112)
        for density in (0, .01, .27, .5, .9, 1):
            for _ in range(40):
                food = {(x, y) for x in range(54) for y in range(7) if rng.random() < density}
                path = route(food)
                self.assertTrue(food.issubset(path))
                self.assertEqual(len(path), len(set(path)))
                for (x, y), (x2, y2) in zip(path, path[1:]):
                    self.assertEqual(abs(x-x2) + abs(y-y2), 1)

    def test_partial_weeks_and_mobile_split(self):
        rng = random.Random(53)
        for density in (0, .01, .27, .5, .9, 1):
            for j in range(7):
                days = [(date(2024, 1, 1) + timedelta(days=i+j), 12 if rng.random() < density else 0)
                        for i in range(366)]
                for mobile in (False, True):
                    with self.subTest(density=density, offset=j, mobile=mobile):
                        svg = render(days, mobile)
                        cells = ElementTree.fromstring(svg).findall('.//{*}rect/{*}title')
                        self.assertEqual(len(days), len(cells))
                        self.assertEqual(svg.count('@keyframes bite'), sum(n > 0 for _, n in days))

    def test_unfinished_day(self):
        self.assertEqual(streaks([1, 3, 0]), (2, 2))
        self.assertEqual(streaks([1, 3, 0, 0]), (0, 2))
        self.assertEqual(streaks([0]), (0, 0))
