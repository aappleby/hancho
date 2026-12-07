set -e
clear
#find . -name build | xargs rm -rf
find . -type d -name build -prune -exec rm -rf {} +
python -m unittest
hancho -lverbose --log.wrap=true
tree build > build/file_tree.txt
diff "build/file_tree.txt" "tests/expected_tree.txt"
echo
echo "***** Pass! *****"
echo
