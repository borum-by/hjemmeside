#!/bin/sh
set -e
exec 9>/tmp/build.lock
flock 9
cd /repo
git fetch origin main
git reset --hard origin/main
hugo --destination /var/www/hugo-public
echo "Build completed at $(date)"