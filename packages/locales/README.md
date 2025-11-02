# locales
Frontend and backend localization files managed by phraseapp

### Pull & tags

For each new file in `<locale>/<locale>.<tag>.json` a new pull target must be added to `.phraseapp.yml`.

- Copy and paste an existing target
- add the name after the locally like en.<some_name>.json as a tag to the new target: `<some_name> == <tag>` (new tag)

```yaml
      -
        file: "./<locale_code>/<locale_name>.<tag>.json"
        params:
          tag: "INSERT_NEW_TAG_HERE"
          encoding: "UTF-8"
          include_empty_translations: true
          fallback_locale_id: 08f48688b1c05aea6036b6bce3caf290
```

Each pull from Phrase adds a backslash to the newline characters. `\n` becomes `\\n` which causes issue at template rendering.
To remove additional backslashes run `make fix` (you need to have Python 3.6+ installed)
