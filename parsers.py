def default(data: dict):
    return [prefix['ipv4Prefix'] for prefix in data['prefixes']]

def ahrefs(data: dict):
    mask = '/32'
    return [prefix+mask for prefix in data['ips']]

def dummy(data: dict):
    return []

PARSERS = {
    'ahrefs': ahrefs,
    'default': default,
    'dummy': dummy
}

def get_parser(parser: str='default'):
    return PARSERS.get(parser)

