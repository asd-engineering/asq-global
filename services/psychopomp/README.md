# Psychopomp

### Description
Psychopomp in Greek mythology is a creature, spirit, angel, or deity whose responsibility is to escort newly deceased souls from Earth to the afterlife.
Their role is not to judge the deceased, but simply to guide them.

This service is responsible for guiding the chat webhook payload messages to the Message Engine (ME) microservice.
It takes the payload from the webhook body, builds a payload for the ME based on it and makes a socket PUSH to the service.

### Setup
To run service locally execute `pipenv install --dev` to install all dependencies and then `make psychopomp`

To run service in a docker container execute `make build`, then `make run`
To stop the service in a container execute `make stop` and `make clean` to remove the built image (if needed)
`make logs` will follow the container logs

### Unit tests
Run `pytest` to run all tests

### Code Linting & Formatting
To fix linting issues execute `make lint-fix`

### API documentation
API documentation of the microservice is available at `http://localhost:8080/docs` and is auto-generated.

### Committing code

We use git [pre-commit](https://pre-commit.com/), so ensure `pre-commit install` has installed properly the hooks in ".git/hooks/pre-commit". After this, normally running git commit -m "update.." will run our quality hooks to ensure a basic sense of coding quality.

### CircleCI

In case of webhook failure, delete the project from circleci and recreate it. It will only delete our webhook history but not our build history in CircleCi.

### Local testing
To test Psychopomp locally you need:
1. Run the service locally as described above.
2. Create a ngrok tunnel to your local port with the Psychopomp (default is 8080).
3. Goto the GetStream dashboard.
4. Select the application you are using locally (by the API key)
5. Goto Chat -> Overview and scroll down to the Webhooks block.
6. Enter the tunnel address into the Webhook URL field of the form and save.

Now all the chat webhook events will be REST API POSTed to your local Psychopomp service.

NOTE! Change to webhook URL to the previous value when finished. Otherwise, other users who are working with the same
chat application may suffer from the Psychopomp outage.
