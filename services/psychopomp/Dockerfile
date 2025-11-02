FROM python:3.8-alpine

WORKDIR /psychopomp
ENV PYTHONPATH /psychopomp

RUN apk add --no-cache \
    bash \
    git \
    gcc \
    build-base \
    libffi-dev

# Install Python requirements
COPY requirements.txt requirements.txt
RUN pip install --upgrade pip
RUN pip install --no-cache-dir -r requirements.txt

# copy files
COPY app app
COPY config config
COPY version.json .

EXPOSE 8080

CMD ["python", "app/server.py"]
