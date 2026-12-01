import copy
import itertools
import random
import unittest

from chunk_reuse import analyze


def model(rectangles, shape=(3, 3), chunks=((1, 1), (1, 2), (2, 1), (2, 2), (3, 3), (4, 4))):
    return {'shape': list(shape), 'item_bytes': 2,
            'layouts': [{'id': f'L{i}', 'chunks': list(c)} for i, c in enumerate(chunks)],
            'queries': [{'id': f'Q{i}', 'rows': list(r), 'cols': list(c)}
                        for i, (r, c) in enumerate(rectangles)]}


def oracle(m, layout):
    """Enumerate actual grid cells and test membership, unlike compressed bands."""
    h, w = m['shape']
    ch, cw = layout['chunks']
    pieces = {}
    for r in range(0, h, ch):
        for c in range(0, w, cw):
            pieces[(r, c)] = {(y, x) for y in range(r, min(r + ch, h))
                             for x in range(c, min(c + cw, w))}
    seen = set()
    result = []
    for q in m['queries']:
        selected = set(itertools.product(range(*q['rows']), range(*q['cols'])))
        touched = {key for key, cells in pieces.items() if cells & selected}
        result.append((len(touched), len(touched - seen), len(selected) * m['item_bytes']))
        seen |= touched
    return result


class GeometryTests(unittest.TestCase):
    def verify(self, m):
        before = copy.deepcopy(m)
        report = analyze(m)
        self.assertEqual(m, before)
        for layout, result in zip(m['layouts'], report['layouts']):
            expected = oracle(m, layout)
            unit = layout['chunks'][0] * layout['chunks'][1] * m['item_bytes']
            self.assertEqual(result['nominal_chunk_bytes'], unit)
            for q, row, (touch, new, requested) in zip(m['queries'], result['queries'], expected):
                self.assertEqual((row['touched_chunks'], row['new_chunks'], row['requested_bytes']),
                                 (touch, new, requested))
                self.assertEqual(row['reused_chunks'], touch - new)
                self.assertEqual(row['cold_bytes'], touch * unit)
                self.assertEqual(row['first_touch_bytes'], new * unit)
                if touch:
                    (a, b), (c, d) = row['chunk_bounds']
                    self.assertEqual((b - a) * (d - c), touch)
                    self.assertLessEqual(a * layout['chunks'][0], q['rows'][0])
                    self.assertGreaterEqual(b * layout['chunks'][0], q['rows'][1])
                    self.assertLessEqual(c * layout['chunks'][1], q['cols'][0])
                    self.assertGreaterEqual(d * layout['chunks'][1], q['cols'][1])
                else:
                    self.assertIsNone(row['chunk_bounds'])
            self.assertEqual(result['cold_bytes'], sum(x[0] for x in expected) * unit)
            self.assertEqual(result['first_touch_bytes'], sum(x[1] for x in expected) * unit)
            self.assertEqual(result['distinct_chunks'], sum(x[1] for x in expected))
            self.assertEqual(result['cold_chunk_touches'], sum(x[0] for x in expected))
            self.assertEqual(result['repeat_bytes'], result['cold_bytes'] - result['first_touch_bytes'])
        self.assertEqual(report['requested_bytes'], sum(x[2] for x in oracle(m, m['layouts'][0])))
        for metric, ids in report['lowest_candidates'].items():
            minimum = min(x[metric] for x in report['layouts'])
            self.assertEqual(ids, [x['id'] for x in report['layouts'] if x[metric] == minimum])

    def test_exhaustive_rectangle_pairs(self):
        intervals = list(itertools.combinations(range(4), 2))
        rectangles = [((0, 0), (0, 0)), *itertools.product(intervals, repeat=2)]
        count = 0
        for length in range(3):
            for queries in itertools.product(rectangles, repeat=length):
                self.verify(model(queries))
                count += 1
        self.assertEqual(count, 1407)  # Six layouts: 8,442 layout-workload checks.

    def test_seeded_rectangles(self):
        rng = random.Random(9172)
        for _ in range(200):
            h, w = rng.randint(1, 10), rng.randint(1, 10)
            queries = [(sorted([rng.randint(0, h), rng.randint(0, h)]),
                        sorted([rng.randint(0, w), rng.randint(0, w)]))
                       for _ in range(rng.randint(0, 12))]
            self.verify(model(queries, (h, w), [(rng.randint(1, 12), rng.randint(1, 12)) for _ in range(3)]))

    def test_union_and_scaling_properties(self):
        m = model([((0, 3), (0, 1)), ((1, 3), (1, 3)), ((0, 1), (2, 3))])
        base = analyze(m)
        reverse = copy.deepcopy(m)
        reverse['queries'].reverse()
        doubled = copy.deepcopy(m)
        doubled['queries'] += [{**q, 'id': q['id'] + 'b'} for q in m['queries']]
        scale = copy.deepcopy(m)
        scale['item_bytes'] *= 7
        transpose = copy.deepcopy(m)
        transpose['shape'].reverse()
        for layout in transpose['layouts']:
            layout['chunks'].reverse()
        for q in transpose['queries']:
            q['rows'], q['cols'] = q['cols'], q['rows']
        for a, b, c, d, e in zip(base['layouts'], analyze(reverse)['layouts'],
                                 analyze(doubled)['layouts'], analyze(scale)['layouts'],
                                 analyze(transpose)['layouts']):
            for metric in ['cold_bytes', 'first_touch_bytes']:
                self.assertEqual(a[metric], b[metric])
                self.assertEqual(a[metric], e[metric])
                self.assertEqual(a[metric] * 7, d[metric])
            self.assertEqual(a['cold_bytes'] * 2, c['cold_bytes'])
            self.assertEqual(a['first_touch_bytes'], c['first_touch_bytes'])

    def test_non_enumerating_large_dimensions(self):
        n = 10**12
        m = model([((0, n), (0, n)), ((0, n), (0, n))], (n, n), [(1, 1)])
        r = analyze(m)['layouts'][0]
        self.assertEqual(r['cold_bytes'], 4 * n * n)
        self.assertEqual(r['first_touch_bytes'], 2 * n * n)
        self.assertEqual(r['queries'][1]['new_chunks'], 0)

    def test_empty_edges_and_padded_cost(self):
        m = model([((4, 5), (4, 5)), ((5, 5), (0, 5))], (5, 5), [(4, 4)])
        self.verify(m)
        r = analyze(m)
        self.assertEqual(r['requested_bytes'], 2)
        self.assertEqual(r['layouts'][0]['cold_bytes'], 32)
        self.assertIsNone(r['layouts'][0]['queries'][1]['chunk_bounds'])

    def test_bounded_worst_shape(self):
        m = model([((i, 256 - i), (i, 256 - i)) for i in range(128)],
                  (256, 256), [(1, 1)] * 8)
        r = analyze(m)
        self.assertEqual(len(r['layouts']), 8)
        self.assertEqual(r['layouts'][0]['distinct_chunks'], 256**2)

    def test_bad_api_models(self):
        good = model([((0, 1), (0, 1))])
        mutations = [lambda m: m.update(shape=[True, 3]),
                     lambda m: m.update(shape=[0, 3]),
                     lambda m: m.update(shape=[10**12 + 1, 3]),
                     lambda m: m.update(item_bytes=1.0),
                     lambda m: m.update(item_bytes=1025),
                     lambda m: m.update(extra=1),
                     lambda m: m.update(layouts=[]),
                     lambda m: m.update(layouts=m['layouts'] * 2),
                     lambda m: m['layouts'][0].update(chunks=[0, 1]),
                     lambda m: m['layouts'][0].update(id='escape\n'),
                     lambda m: m['queries'][0].update(rows=[2, 1]),
                     lambda m: m['queries'][0].update(cols=[0, 4]),
                     lambda m: m['queries'][0].update(rows=[-1, 1]),
                     lambda m: m.update(queries=m['queries'] * 129),
                     lambda m: m.update(queries=m['queries'] * 2)]
        for mutate in mutations:
            m = copy.deepcopy(good)
            mutate(m)
            with self.subTest(m=m), self.assertRaises(ValueError):
                analyze(m)
        for m in [None, [], 'x', 1, {'shape': [1, 1]}]:
            with self.assertRaises(ValueError):
                analyze(m)


if __name__ == '__main__':
    unittest.main()
