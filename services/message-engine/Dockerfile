# python version 3.9.5
FROM surnet/alpine-python-wkhtmltopdf:3.9.5-0.12.6-full

WORKDIR /srv

RUN apk update
RUN apk add --no-cache \
    bash \
    gcc \
    build-base

RUN mkdir ../logs

COPY srv/requirements.txt .

RUN pip install -r requirements.txt

COPY srv .

EXPOSE 4222

CMD ["python", "server.py"]
