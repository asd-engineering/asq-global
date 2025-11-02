"""
app.helpers.event_tree
"""

from typing import Any, Dict


class EventTree(dict):
    """
    Dictionary-like storage where branches are built immediately on initialization rather than defining each child
    individually.

    For example:
    tree = dict()

    If you try to set the second level child of a non-existent parent key, you'll get KeyError:

    tree['parent']['child'] = 'something'
    Will raise KeyError as the `tree` dictionary doesn't have `parent` key yet. In this case you would normally create
    a key `parent` and then set a child key `child` assigning a value to it.

    This helper class allows you to set nested child keys immediately despite the depth level.

    tree = dict()
    tree['parent']['child_1']['child_2']['child_3'] = 3
    will end up with:
    {
        'parent': {
            'child_1': {
                'child_2': {
                    'child_3': 3
                }
            }
        }
    }
    avoiding any KeyError exceptions.

    Optional keyword argument is `key_defaults` where you can specify which exactly keys must have a type distinct
    from the EventTree.
    Example:
    tree = EventTree()
    tree['parent']['child'] = 1

    The default tree is
    {
        'parent': {
            'child': 1,
        }
    }  <-- `child` has been created as a nested EventTree instance by default

    tree = EventTree(key_defaults={'child': list})
    tree['parent']['child'].append(1)

    The child type is now `list` and you can immediately append some values to it.
    {
        'parent': {
            'child': [1],
        }
    }

    Possible pitfalls: The bad lookup will fail silently and will remain in the dictionary.
    Example:

    tree = {
        'parent': {
            'child': 1,
        }
    }
    tree['parent']['chidl'] will not raise any exceptions but will create a new branch with the misspelled key name.
    """

    _key_defaults: Dict[str, type]

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__()
        self._key_defaults = kwargs.get('key_defaults', {})

    def __missing__(self, key: Any) -> Any:
        """
        This magic method gets called by __getitem__ for missing dictionary keys.
        It sets the missing key so the KeyError won't be raised in case of missing key.
        The value of the new key is a new EventTree instance.
        """

        if key in list(self._key_defaults.keys()):
            self[key] = self._key_defaults[key]()
        else:
            self[key] = type(self)(key_defaults=self._key_defaults)

        return self[key]
