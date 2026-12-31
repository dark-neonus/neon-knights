#!/usr/bin/env bash
# scripts/new_object.sh NEW_ID "Name" --from EXISTING_ID
exec python3 "$(dirname "$0")/new_content.py" object "$@"
