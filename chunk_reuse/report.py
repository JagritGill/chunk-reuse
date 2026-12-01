"""Deterministic text output; identifiers are validated ASCII labels."""


def render(report):
    lines = [f"Requested bytes (including repeats): {report['requested_bytes']}",
             'Full nominal chunks; cold per query versus initially empty unlimited retention.']
    for layout in report['layouts']:
        lines.append(f"{layout['id']}: cold={layout['cold_bytes']} first-touch={layout['first_touch_bytes']} "
                     f"repeat={layout['repeat_bytes']} distinct-chunks={layout['distinct_chunks']}")
        for row in layout['queries']:
            lines.append(f"  {row['id']}: touched={row['touched_chunks']} new={row['new_chunks']} "
                         f"reused={row['reused_chunks']}")
    for metric, ids in report['lowest_candidates'].items():
        lines.append(f"Lowest {metric}: {', '.join(ids)}")
    return '\n'.join(lines)
