# syntax=docker/dockerfile:experimental
# https://pythonspeed.com/articles/multi-stage-docker-python/
FROM asq-python-backend:local

ARG REQUIREMENT_FILE=requirements.txt

WORKDIR /backend

# start development code

RUN apt-get update && apt-get install --no-install-recommends -y \
    ca-certificates \
    wget \
    curl \
    make \
    gnupg2 \
    lsb-release \
    git \
    && apt-get purge --auto-remove -y \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Install PostgreSQL client
# https://wiki.postgresql.org/wiki/Apt#Quickstart
RUN curl https://www.postgresql.org/media/keys/ACCC4CF8.asc | gpg --dearmor | tee /etc/apt/trusted.gpg.d/apt.postgresql.org.gpg >/dev/null
RUN echo "deb http://apt.postgresql.org/pub/repos/apt $(lsb_release -cs)-pgdg main" > /etc/apt/sources.list.d/pgdg.list
RUN apt update && apt -y install postgresql-client-12


# acquire dbmate
RUN wget -O /usr/local/bin/dbmate https://github.com/amacneil/dbmate/releases/download/v1.11.0/dbmate-linux-amd64
RUN chmod +x /usr/local/bin/dbmate

# end development code

# Install Python requirements
COPY apps/backend/requirements.txt requirements.txt
#COPY apps/backend/requirements-dev.txt requirements-dev.txt
RUN pip install -r requirements.txt
#RUN if [ ${REQUIREMENT_FILE} == "requirements.txt" ]; then echo 1; else pip install -r requirements-dev.txt; fi

# copy files
COPY apps/backend/backend backend
RUN rm -rf backend/tests
COPY apps/backend/config config
COPY docs/asq-api-docs asq-api-docs
#https://stackoverflow.com/questions/51115856/docker-failed-to-export-image-failed-to-create-image-failed-to-get-layer
RUN true
COPY apps/backend/start.sh .
RUN true
COPY apps/backend/version.json .

EXPOSE 8000

CMD ["sh", "start.sh"]  
