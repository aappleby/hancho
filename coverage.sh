set -e
clear
find . -type d -name build -prune -exec rm -rf {} +
#rm -rf build
#rm -rf scratch/build
#rm -rf tests/build
#python -m unittest
coverage erase
coverage run -a -m unittest
coverage run -a hancho.py -lverbose
coverage html
