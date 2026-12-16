
def ahrefs(data: dict):
    mask = '/32'
    return [prefix+mask for prefix in data]

def dummy(data: dict):
    return []

PARSERS = {
    'ahrefs': ahrefs,
    'dummy': dummy
}
KEYS = {
    'ahrefs': 'ips',
}

def get_parser(parser: str):
    return PARSERS.get(parser)

def get_key(parser: str):
    return KEYS.get(parser)