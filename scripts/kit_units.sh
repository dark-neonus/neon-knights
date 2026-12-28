#!/bin/sh
# Units on the kit of their people: scripts/kit_units.sh <race> [ids]. A race needs assets_src/units/kit/<race>_sheet.py (its picture)
# and assets_src/units/kit_<race>.py (its units, listed as ("X-U01", "Name", function)). No ids: the units whose source changed.
# Rebuilt units show plain until scripts/unit_maps.sh <race> <ids> has baked their surface again.
cd "$(dirname "$0")/.."
exec tools/voice/env/bin/python assets_src/units/kit/drive.py "$@"
