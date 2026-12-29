#!/bin/sh
# Select the locked library profile, then run the requested command.
set -eu

profile="${PYBOG_PROFILE:-buildings14}"
case "$profile" in
  buildings14|standard231) ;;
  *)
    echo "pybog-toolchain: unknown PYBOG_PROFILE '$profile' (buildings14 or standard231)" >&2
    exit 2
    ;;
esac

export PYBOG_PROFILE="$profile"
export MODELICAPATH="/opt/pybog/profiles/${profile}${PYBOG_SOURCE_PATH:+:$PYBOG_SOURCE_PATH}"
export PYBOG_IN_TOOLCHAIN=1

if [ "$#" -eq 0 ]; then
  set -- python3 /opt/pybog/smoke.py
fi

exec "$@"
