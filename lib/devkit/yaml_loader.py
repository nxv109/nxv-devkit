"""Read a YAML file with the stdlib only: PyYAML when installed, else `ruby` (shipped with macOS)."""
import json
import shutil
import subprocess


class ConfigError(ValueError):
    """The config cannot be used (unreadable file, a target without a valid repo)."""


def load_with_pyyaml(path):
    try:
        import yaml
    except ImportError:
        return None
    with open(path, encoding="utf-8") as handle:
        try:
            return yaml.safe_load(handle) or {}
        except yaml.YAMLError as exc:
            raise ConfigError("%s is not valid YAML:\n%s" % (path, exc))


def load_with_ruby(path):
    ruby = shutil.which("ruby")
    if not ruby:
        return None
    script = "require 'yaml'; require 'json'; puts JSON.generate(YAML.safe_load(File.read(ARGV[0])) || {})"
    proc = subprocess.run([ruby, "-e", script, path], capture_output=True, text=True)
    if proc.returncode != 0:
        raise ConfigError("%s is not valid YAML:\n%s" % (path, proc.stderr.strip()))
    return json.loads(proc.stdout)


LOADERS = [load_with_pyyaml, load_with_ruby]


def read_yaml(path):
    for loader in LOADERS:
        data = loader(path)
        if data is not None:
            return data
    raise ConfigError("Reading %s needs PyYAML (pip3 install --user pyyaml) or ruby." % path)
