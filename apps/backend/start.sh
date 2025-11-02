#!/bin/bash

# Acquire options
while getopts p:i: option
  do
  case "${option}"
    in
    p) ARG_PORT=${OPTARG};;
    i) ARG_INIT_SCRIPT=${OPTARG};;
  esac
done

# Set args or catch environment variables
PORT="${ARG_PORT:-$BACKEND_PORT}"
INIT_SCRIPT="${ARG_INIT_SCRIPT:-$PRE_SERVER_INIT}"

# The directory may be changed in the init script,
# so we save it in a variable
dir=$(pwd)

# Execute the pre server initialization code
eval $INIT_SCRIPT

# Ensure we stay in the same directory
cd $dir

stop() {
    echo "Exiting"
    echo "Stopping server"
    PID="$(pgrep -P $(pgrep -f adev)) $(pgrep -f adev)"
    if [ -n "$PID" ] ; then kill -s SIGTERM $PID ; fi
}

# Stop child processes when the script exits
trap stop EXIT

# Start server
echo "Starting server"

if [ "$ENVIRONMENT" = "local" ]
then
  python backend/server.py &
else
  adev runserver -p $PORT -v backend/server.py &
fi

wait
