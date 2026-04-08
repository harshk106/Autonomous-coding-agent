import json
import os

CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config.json")

_config = None


def load_config():
    global _config
    with open(CONFIG_PATH, "r") as f:
        _config = json.load(f)
    return _config


def get_config():
    if not _config:
        load_config()
    return _config


def save_config(cfg):
    global _config
    _config = cfg
    with open(CONFIG_PATH, "w") as f:
        json.dump(cfg, f, indent=2)
