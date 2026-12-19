"""Weak contract fixture: sensitive names, trivial clauses."""


def requires(fn):
    return fn


def ensures(fn):
    return fn


@ensures(lambda result: result is not None)
def parse_upload(data):
    return data


@requires(lambda token, key, now: len(token) <= 4096 and key is not None)
@ensures(lambda result: isinstance(result, dict))
def verify_token(token, key, now):
    # FIXME: expiry check still missing
    return {}
