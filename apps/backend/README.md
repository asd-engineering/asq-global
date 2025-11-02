# ASQ Global - Backend

### Setup

**Requirements**
* Install python 3.11.x: `sudo ./scripts/install_py3116.sh`
* Have pip3 installed
* Run `./make.sh init` to install pipenv (for Mac OS X: https://github.com/pypa/pipenv#installation)
* Make setup_env (and re-run on each pre-commit script update)
* Add a local settings folder: `cp -r config/local.example/ config/local/`
* Install dependencies for the `tartiflette` package: https://tartiflette.io/docs/tutorial/install-tartiflette#installation-dependencies
* Check that the latest version of `bison` installed: `bison -V`. For Mac OS X if the version of `bison` is not the latest, try:
```
brew unlink bison
brew install bison
brew link bison --force
echo 'export PATH="/usr/local/opt/bison/bin:$PATH"' >> ~/.bash_profile
export LDFLAGS="-L/usr/local/opt/bison/lib"
source ~/.bash_profile
bison -V
```

**Settings**
Here we load all environment variables `backend/main/settings.py`
Based on ENV_CONFIG we search for a config_file in config/${ENV_CONFIG}/config.yaml.

Secrets are now sourced exclusively from environment variables.
Configuration files use `${ENV_VAR}` placeholders so make sure the matching
variables are exported (for example via `.env`, direnv or your process manager)
before starting the backend.

Weight of variables:
1. We load environment variables first
2. Second we load the config.yaml
3. Environment variables have precedence over the config.
4. If get_env("REDIS_HOST", '0.0.0.0') is loaded then we ignore REDIS_HOST from config.yaml.

**Environment**
* Prepare pipenv: `make prepare`
* Install dependencies: `make install`
* For Mac OS X if there is an error within installing the `powa-web` package, try:
```
pipenv install psycopg2==2.7.7
```
* Install submodules: `make submodule`
* Start redis, postges: `docker-compose up -d`
* Ensure Postgres Role is set to search for asq schema: `ALTER ROLE <db_user> SET search_path TO asq,public,cron;`
* Install PostgreSQL Client (psql): https://www.compose.com/articles/postgresql-tips-installing-the-postgresql-client/
* Install dbmate: https://github.com/amacneil/dbmate#installation
* Setup database with mocked data: `make db_reset` and then `make db_mock`

**Start**

This assumes you have installed and configured PostgreSQL and Redis.

* Run `make start`
* Run without make: `pipenv run bash start.sh -p 8000`

### Migrations
Migrations are stored in the submodule at `backend/db/migrations`.
You need to pull the latest version of it by running `make submodule`.

Note: By default the postgres_local docker instance credentials are stored in the Makefile

Generate migration file: `make msg="migrate_venues" db_migrate`

Upgrade database: 
- Just schema `make db_up`
- Including system tables `make db_setup`

Overrule default DATABASE_URL => `make db_mock -e DATABASE_URL="<URI>"`

### Committing code

We use git [pre-commit](https://pre-commit.com/), so ensure `pre-commit install` has installed properly the hooks in ".git/hooks/pre-commit". After this, normally running git commit -m "update.." will run our quality hooks to ensure a basic sense of coding quality.

**skipping hooks**

`SKIP=flake8 git commit -m "[your message]"`

**skip CircleCI**

By adding a [ci skip] or [skip ci] tag anywhere in a commit’s title or description CircleCi will not run.

`git commit -m "<name> [ci skip]" -m "or <description> [ci skip]"`

### Unit tests

Run Pytest:

1. `pipenv run pytest`
2. With extended logs `pipenv run pytest -v`
3. With debugger (is activated on failure only): `pipenv run pytest -v --pdb`
4. Run single module test: `pipenv run pytest backend/tests/test_venue.py`
5. Run specific test `pipenv run pytest backend/tests/test_venue.py::TestDeletedVenue`
6. Run tests in a loop `make test_seq COUNT=20 TEST_PATH=backend/tests/space/test_space.py` where COUNT - number of iterations to run and TEST_PATH - the path of the tests to run in a loop

### Cypress tests
To run cypress tests and test UI run `make compose-reload` to have the system up and running,
then open the cypress project locally `https://github.com/we-meet/cypress` and execute `npm run cy:open`

### Postgres

1. Run `docker logs postgres_local` to get the last 300 lines from Postgres logs

## CircleCI

Use the circleCI to run jobs locally. Install via `curl -fLSs https://circle.ci/cli | bash`

[Docs](https://circleci.com/docs/2.0/local-cli/#installation)

**Job Execution**

A job equals a workflow and can be executed by `circleci local execute --job <workflow_name>`. Currently, we have test and deploy workflow.

**Local Cache**

A possible workaround, yet to be tested and [confirmed](https://www.cloudesire.com/dependencies-caching-on-local-circleci-builds/).

## Docker

### Commands

Copy a file from the container: `docker cp $container_id:$source_path $destination_path`

### Issues

**Ubuntu**

Case: docker-compose golang error:

```
SIGABRT: abort
PC=0x7f4450b4de97 m=0 sigcode=18446744073709551610
signal arrived during cgo execution
```
Resolution: `sudo dpkg -r --force-depends golang-docker-credential-helpers`

Notes: https://github.com/docker/docker-credential-helpers/issues/103

**Stop/Kill**

For anyone that does not wish to completely purge AppArmor.

Check status: ``sudo aa-status``

Shutdown and prevent it from restarting:
* ``sudo systemctl disable apparmor.service --now``

Unload AppArmor profiles:
* ``sudo service apparmor teardown``

Check status: ``sudo aa-status``

You should now be able to stop/kill containers.
* ``docker stop [name]`` or ``docker kill [name]``

Now:
* ``sudo service apparmor start``
* ``sudo systemctl enable apparmor.service --now``

**Docker-proxy**

A system crash might prevent docker from releasing redis and postgres port 5432 & 6379.

* Find ports with `netstat -lnp -t` or `sudo ss -tulpn` or `netstat -an | egrep ":(6379|5432)"`
* Follow steps described here https://github.com/moby/moby/issues/26527

### Code Linting & Formatting

* [flake8](http://flake8.pycqa.org/en/latest/)
* [black](https://black.readthedocs.io/en/latest/the_black_code_style.html#line-length)
* [autopep8](https://github.com/hhatto/autopep8)
* [bandit](https://bandit.readthedocs.io/en/latest/)
* [mypy](https://github.com/python/mypy)
* [monkeytype](https://github.com/Instagram/MonkeyType)

To run automated python types annotation adding execute `monkeytype apply some.module`
Example: `monkeytype apply backend.apps.account.stores.specific_account`
This will parse the variables at the runtime and add the type annotations.

### Exposing localhost to the external www (tunnelling)
1. Download ngrok tunnel from https://dashboard.ngrok.com/get-started and install locally
2. Sign in for getting access token and execute `./ngrok authtoken <token>`
3. Fire up ngrok server by pointing it to the port where your local backend server is running: 
`./ngrok http 8000`
4. Copy forward link `https://xxxxxx.ngrok.io` for getting the possibility to use local env outside.
5. Change the backend container settings variable `BACKEND_URL` to the ngrok forward link from the previous step.
6. Run the backend.

Alternative way with using the 1ts.me server
1. Run `make 1ts_me` and the 1ts.me server will be started tunnelling the 8000 port.


## GraphQL schema

To refresh GraphQL schema run `make refresh_schema`.
The updated `schema.graphql` file can be then found in the `wm-api-docs` folder
located at `../docs/wm-api-docs` within the monorepo structure.
