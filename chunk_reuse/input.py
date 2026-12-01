"""Bounded JSON input. Only the explicitly supplied model file is opened."""

import json
import os
import re
import stat

MAX_BYTES = 65536
MAX_AXIS = 10**12


def _fields(value, expected, label):
    if type(value) is not dict or set(value) != set(expected):
        raise ValueError(f"{label}: unexpected or missing fields")


def _integer(value, low, high, label):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{label}: integer outside supported range")


def _pair(value, low, high, label):
    if type(value) is not list or len(value) != 2:
        raise ValueError(f"{label}: expected two integers")
    for number in value:
        _integer(number, low, high, label)


def _ids(items, label):
    seen = set()
    for item in items:
        name = item.get('id') if type(item) is dict else None
        if type(name) is not str or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,31}', name):
            raise ValueError(f"{label}: invalid id")
        if name in seen:
            raise ValueError(f"{label}: duplicate id")
        seen.add(name)


def validate(model):
    """Validate the public API model without changing it."""
    _fields(model, ['shape', 'item_bytes', 'layouts', 'queries'], 'model')
    _pair(model['shape'], 1, MAX_AXIS, 'shape')
    _integer(model['item_bytes'], 1, 1024, 'item_bytes')
    layouts, queries = model['layouts'], model['queries']
    if type(layouts) is not list or not 1 <= len(layouts) <= 8:
        raise ValueError('layouts: expected 1..8 entries')
    if type(queries) is not list or len(queries) > 128:
        raise ValueError('queries: expected 0..128 entries')
    _ids(layouts, 'layouts')
    _ids(queries, 'queries')
    for layout in layouts:
        _fields(layout, ['id', 'chunks'], 'layout')
        _pair(layout['chunks'], 1, MAX_AXIS, 'chunks')
    for query in queries:
        _fields(query, ['id', 'rows', 'cols'], 'query')
        for axis, size in zip(['rows', 'cols'], model['shape']):
            _pair(query[axis], 0, size, axis)
            if query[axis][0] > query[axis][1]:
                raise ValueError(f'{axis}: reversed interval')


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate JSON key')
        result[key] = value
    return result


def _number(text):
    if len(text.lstrip('-')) > 40:
        raise ValueError('JSON integer too long')
    return int(text)


def _reject_number(_):
    raise ValueError('only JSON integers are supported')


def load(path):
    """Read a bounded regular file; parent paths must be trusted and stable."""
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, 'rb') as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_BYTES:
            raise ValueError('input must be a regular file of at most 65536 bytes')
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError('input exceeds 65536 bytes')
    try:
        model = json.loads(raw.decode('utf-8'), object_pairs_hook=_object,
                           parse_int=_number, parse_float=_reject_number,
                           parse_constant=_reject_number)
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise ValueError('invalid supported JSON input') from exc
    validate(model)
    return model
