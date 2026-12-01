"""Rectangle geometry, with no iteration over array cells or chunk grids."""

from .input import validate


def _intervals_union(intervals):
    merged = []
    for start, stop in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(stop, merged[-1][1])
        else:
            merged.append([start, stop])
    return merged


def _bounds(query, chunks):
    if query['rows'][0] == query['rows'][1] or query['cols'][0] == query['cols'][1]:
        return None
    return [[query[axis][0] // chunk, (query[axis][1] - 1) // chunk + 1]
            for axis, chunk in zip(['rows', 'cols'], chunks)]


def _layout(model, layout):
    rectangles = [_bounds(query, layout['chunks']) for query in model['queries']]
    edges = sorted({edge for rect in rectangles if rect for edge in rect[0]})
    # Every request either covers a whole compressed row band or misses it.
    bands = [(a, b, []) for a, b in zip(edges, edges[1:])]
    chunk_bytes = layout['chunks'][0] * layout['chunks'][1] * model['item_bytes']
    ledger = []
    for query, rect in zip(model['queries'], rectangles):
        touched = new = 0
        if rect:
            (r0, r1), (c0, c1) = rect
            touched = (r1 - r0) * (c1 - c0)
            for a, b, covered in bands:
                if r0 <= a and b <= r1:
                    before = sum(y - x for x, y in covered)
                    updated = _intervals_union([*covered, [c0, c1]])
                    after = sum(y - x for x, y in updated)
                    new += (b - a) * (after - before)
                    covered[:] = updated
        requested = ((query['rows'][1] - query['rows'][0]) *
                     (query['cols'][1] - query['cols'][0]) * model['item_bytes'])
        ledger.append({'id': query['id'], 'chunk_bounds': rect,
                       'requested_bytes': requested, 'touched_chunks': touched,
                       'new_chunks': new, 'reused_chunks': touched - new,
                       'cold_bytes': touched * chunk_bytes,
                       'first_touch_bytes': new * chunk_bytes})
    cold = sum(row['cold_bytes'] for row in ledger)
    first = sum(row['first_touch_bytes'] for row in ledger)
    return {'id': layout['id'], 'chunks': list(layout['chunks']),
            'nominal_chunk_bytes': chunk_bytes,
            'cold_chunk_touches': sum(row['touched_chunks'] for row in ledger),
            'distinct_chunks': sum(row['new_chunks'] for row in ledger),
            'cold_bytes': cold, 'first_touch_bytes': first,
            'repeat_bytes': cold - first, 'queries': ledger}


def analyze(model):
    """Return exact counts for the declared model, leaving the input unchanged."""
    validate(model)
    layouts = [_layout(model, layout) for layout in model['layouts']]
    minima = {metric: [layout['id'] for layout in layouts
                      if layout[metric] == min(x[metric] for x in layouts)]
              for metric in ['cold_bytes', 'first_touch_bytes']}
    return {'schema_version': 1, 'shape': list(model['shape']),
            'item_bytes': model['item_bytes'],
            'requested_bytes': sum(row['requested_bytes'] for row in layouts[0]['queries']),
            'layouts': layouts, 'lowest_candidates': minima}
