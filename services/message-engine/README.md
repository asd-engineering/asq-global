# Message Engine
Microservice is responsible for communication with users by sending e-mails and/or SMS.

**Settings**

* Install submodule `locales`:
```
git submodule sync --recursive
git submodule update --init --recursive
```

* Disable real SMS sending for development process
```
Ensure WORK_ENV environment variable is set to `DEVELOP` value
```
