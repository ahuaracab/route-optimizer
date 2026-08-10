import os


def read_bool(name: str, default: str) -> bool:
    return os.environ.get(name, default) == '1'


def read_list(name: str, default: str) -> list[str]:
    return [item.strip() for item in os.environ.get(name, default).split(',') if item.strip()]
