# Cypress
Cypress End 2 End and Functional testing for ASQ Global frontend and backend.

### Entrypoint

FRONTEND_URL='http://localhost:3000' BACKEND_URL='http://localhost:8000' MAILCATCHER_URL='http://localhost:1080' bash docker-entrypoint.sh

## Usage

### Terminal

Run one spec file by passing it as args to npm: `npm run spec  <spec_file>` i.e. `'cypress/integration/api/auth.spec.js'

During the Cypress run (`cypress run` or `cypress open`) all browser logs are printed to the terminal.
https://github.com/archfz/cypress-terminal-report/tree/4.x.x
Note: `cypress-terminal-report` version is stick to 4.1.3 which is compatible with the current cypress version.
Mind upgrading the dependency version to higher one when upgrading cypress.

## Ubuntu Dependencies
sudo apt-get install xvfb libgtk-3-dev libnotify-dev libgconf-2-4 libnss3 libxss1 libasound2

### Debugging
https://stackoverflow.com/questions/52502130/debugging-cypress-tests-in-visual-studio-code

# Recordings

Key: --record --key 9c5d6cd7-cc07-4756-849d-b9d4773eb275

# Localization test
All tests are running on a NL locale by default. To run tests with EN locale (and test English version) you need to
change `export const defaultLanguage` to `languages.en` in the `cypress/data/settings.js` file.

# Install submodules
run `npm run submodule`

# Husky
https://typicode.github.io/husky/getting-started.html
Husky is a tool that allows us to run scripts before commits are made. This is useful for running tests before pushing

Available pre-commit hooks:
1. Branch name validation.
Husky would validate the current branch name against the pattern we use in the project.
To enable husky execute `npx husky-init`
To add an existing hook (.husky/pre-commit) to husky, execute `npx husky add .husky/pre-commit "npm run precommit"`
