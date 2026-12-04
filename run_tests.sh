set -e
clear
rm -rf build
rm -rf scratch/build
rm -rf tests/build
python -m unittest
hancho -lverbose --log.wrap=true
tree build > build/file_tree.txt
diff "build/file_tree.txt" "tests/expected_tree.txt"
echo
echo "***** Pass! *****"
echo
