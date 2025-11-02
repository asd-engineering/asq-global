#!/bin/bash
DBMATE_VERSION=v1.11.0

sudo curl -fsSL -o /usr/local/bin/dbmate https://github.com/amacneil/dbmate/releases/download/$DBMATE_VERSION/dbmate-linux-amd64
sudo chmod +x /usr/local/bin/dbmate
