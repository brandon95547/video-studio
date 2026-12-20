#!/bin/bash
# Double-click to start Video Studio. Keep this window open while you work.
cd "$(dirname "$0")" || exit 1
[ -d app/node_modules ] || npm --prefix app ci
npm --prefix app run build || { echo "Video Studio could not be built; see above."; read -r -p "Press Return to close."; exit 1; }
URL="http://localhost:${PORT:-5210}"
# Open the page once the server answers, not before: it starts after this line.
(for _ in $(seq 1 60); do curl -s -o /dev/null "$URL" && exec open "$URL"; sleep 0.5; done) &
bin/studio app
