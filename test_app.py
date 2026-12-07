"""Run with python test_app.py. No extra test dependencies needed."""
import random
import unittest
from app import merge_sort, parse_input, final_outputs, run_simulation


class CampusFlowTests(unittest.TestCase):
    def check_sort(self, data, expected):
        original = data.copy()
        trace = []
        self.assertEqual(merge_sort(data, trace), expected)
        self.assertEqual(data, original)
        for frame in trace:
            # Built-in sorting is used ONLY for verifying results in tests.
            self.assertEqual(sorted(frame['stops']), sorted(original))
        self.assertEqual(trace[-1]['stops'], expected)

    def test_normal(self):
        self.check_sort([('A', 42), ('B', 18), ('C', 65)], [('C', 65), ('A', 42), ('B', 18)])

    def test_ties_stable(self):
        self.check_sort([('A', 20), ('B', 20), ('C', 40)], [('C', 40), ('A', 20), ('B', 20)])

    def test_empty_algorithm(self):
        self.check_sort([], [])

    def test_single(self):
        self.check_sort([('A', 15)], [('A', 15)])

    def test_already_sorted(self):
        data = [('A', 50), ('B', 30), ('C', 10)]
        self.check_sort(data, data)

    def test_reverse_sorted(self):
        self.check_sort([('A', 10), ('B', 30), ('C', 50)], [('C', 50), ('B', 30), ('A', 10)])

    def test_zero(self):
        self.check_sort([('A', 0), ('B', 10), ('C', 0)], [('B', 10), ('A', 0), ('C', 0)])
        self.assertIn('No students', final_outputs([('A', 0)])[1])

    def test_valid_input(self):
        self.assertEqual(parse_input(' A, 2\n\nB, 0 '), [('A', 2), ('B', 0)])

    def test_invalid_input(self):
        for text in ['', '   ', 'A, -1', 'A, 2.5', 'A, hello', 'A', ', 10',
                     'A, 1\na, 2', 'A, 1000001', 'A, 1, 2', 'X'*61 + ', 1',
                     '\n'.join(f'S{i}, 1' for i in range(21))]:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_input(text)

    def test_simulation_output(self):
        frames = list(run_simulation('A, 3\nB, 7', 0))
        self.assertEqual(frames[-1][2], [[1, 'B', 7], [2, 'A', 3]])
        self.assertIn('Prioritize B', frames[-1][3])
        self.assertIn('Input error', list(run_simulation('A, -1', 0))[-1][1])

    def test_tie_recommendation(self):
        self.assertIn('Joint highest crowd', final_outputs([('A', 5), ('B', 5)])[1])

    def test_randomized_against_reference(self):
        rng = random.Random(121)
        for size in range(21):
            data = [(f'Stop {i}', rng.randrange(8)) for i in range(size)]
            self.check_sort(data, sorted(data, key=lambda stop: stop[1], reverse=True))


if __name__ == '__main__':
    unittest.main(verbosity=2)
