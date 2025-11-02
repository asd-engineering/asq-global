"""
scripts.corrector
"""

import os
import re
from pathlib import Path


def prettify() -> None:
    """
    Phrase app adds additional escape symbol to the newline character.
    As a result `\n` becomes `\\n` when pulling from Phrase.
    This script fixes double backslash all over the json files in the project.
    """

    path_to_jsons_root = Path(__file__).parent.parent

    json_file_paths = []
    for root, folders, files in os.walk(path_to_jsons_root):
        for file_name in files:
            if file_name.endswith('json'):
                json_file_paths.append(os.path.join(root, file_name))

    corrected_symbols = 0

    for file_path in json_file_paths:
        with open(file_path, 'r+') as json_file:
            file_content = json_file.read()

            bad_symbols = re.findall(r'(\\\\)', file_content)

            new_content = re.sub(r'(\\\\)', '\\\\', file_content)

            bad_symbols_after_correction = re.findall(r'(\\\\)', new_content)

            if bad_symbols and not bad_symbols_after_correction:
                corrected_symbols += len(bad_symbols)

            json_file.seek(0)
            json_file.write(new_content)
            json_file.truncate()

    print(f'{corrected_symbols = }')


if __name__ == '__main__':
    prettify()
