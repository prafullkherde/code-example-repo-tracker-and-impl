PIPFILE_CONTENT = """
[[source]]
url = "https://pypi.org/simple"
verify_ssl = true
name = "pypi"

[packages]
requests = "==2.28.1"
flask = ">=2.0,<3.0"

[dev-packages]
pytest = "*"
"""

def _parse_section(lines, start_index):
    """Parse a simple ``key = value`` section until a blank line or new ``[``.

    Returns a dict of key/value pairs and the index of the line where the
    section ends.
    """
    data = {}
    i = start_index
    while i < len(lines):
        line = lines[i].strip()
        if not line or line.startswith("["):
            break
        if "=" in line:
            key, value = line.split("=", 1)
            data[key.strip()] = value.strip().strip('"')
        i += 1
    return data, i

def list_packages(pipfile_content: str = PIPFILE_CONTENT) -> dict[str, str]:
    """Return a mapping of package names to version specifiers from a Pipfile.

    The implementation is deliberately simple – it only handles the ``[packages]``
    table and expects each entry to be on its own line in the form ``name = "spec"``.
    """
    lines = pipfile_content.strip().splitlines()
    packages = {}
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if line == "[packages]":
            packages, i = _parse_section(lines, i + 1)
            break
        i += 1
    return packages

if __name__ == "__main__":
    pkgs = list_packages()
    if pkgs:
        print("Found packages:")
        for name, spec in pkgs.items():
            print(f"- {name} {spec}")
    else:
        print("No packages found in the Pipfile.")
