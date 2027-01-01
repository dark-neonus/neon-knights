#!/bin/sh
# After adding pictures: imports them, then turns mipmaps on (they are drawn smaller than they are) and imports again.
cd "$(dirname "$0")/../.."
run() { scripts/turn.sh tools/godot/godot --path game --headless --import 2>&1 | grep -iE "error" ; }
run
grep -l "mipmaps/generate=false" $(find game/ui/art/skins game/ui/art/commanders game/ui/kit/icons -name "*.import") 2>/dev/null | xargs -r sed -i 's/mipmaps\/generate=false/mipmaps\/generate=true/'
run
true
