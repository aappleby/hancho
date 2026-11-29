set -e
clear
rm -rf build
rm -rf scratch/build
rm -rf tests/build
python -m unittest
hancho -lverbose --log.wrap=true
echo
echo
hancho -f scratch/build.hancho --log.level=verbose --log.wrap=true
