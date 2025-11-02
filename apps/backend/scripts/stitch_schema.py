"""
scripts.stitch_schema
"""

import os
from glob import glob
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_ROOT.parents[1]
base_dir = BACKEND_ROOT / 'backend' / 'apps'
target_schema_path = REPO_ROOT / 'docs' / 'asq-api-docs' / 'schema.graphql'


def collect_sdl() -> str:
    """
    Recursively collect all the distributed graphql schemas into a list of paths.
    Then join all the schemas into one string.
    """

    full_sdl = ''
    _full_sdl = []
    sdl_files_list = []
    sdl_files_list += glob(str(base_dir / '**/*.graphql'), recursive=True)

    # Convert SDL files into big schema and parse it
    for filepath in sdl_files_list:
        with open(filepath, mode='r') as sdl_file:
            _full_sdl.append(sdl_file.read())

    for s in sorted(_full_sdl):
        full_sdl += s

    return full_sdl


def stitch_schema(joined_sdl: str) -> None:
    """
    Write the collected sdl schema from string to a file.
    """

    with open(target_schema_path, mode='w') as schema_file:
        schema_file.write(joined_sdl)


if __name__ == '__main__':
    sdl = collect_sdl()
    stitch_schema(joined_sdl=sdl)
