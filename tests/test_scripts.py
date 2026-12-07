import os
import shlex
import shutil
import subprocess
import sys
import unittest

import hancho

# FIXME we need tests that actually load .hancho files, repos, nested loads, etc.

# --------------------------------------------------------------------------------------------------

def setUpModule() -> None:
    os.chdir(os.path.dirname(__file__))
    shutil.rmtree("scripts/build", ignore_errors=True)
    sys.stdout.flush()

# --------------------------------------------------------------------------------------------------

class TestScripts(unittest.TestCase):
    def setUp(self) -> None:
        self.maxDiff = 99999999
        pass

    def tearDown(self) -> None:
        sys.stdout.flush()

    def check_command(self, command : str) -> None:
        result = subprocess.run(shlex.split(command), capture_output = True, text = True)
        self.assertEqual(
            0, result.returncode,
            msg = f"{hancho.Log.RESET}\nCommand   {command!r}\n"
                  f"Directory {os.getcwd()!r}\n"
                  f"Returned  {result.returncode}\n"
                  f"stdout:\n{result.stdout}\n"
        )

    def check_script(self, dir : str, filename : str) -> None:
        stem = os.path.splitext(os.path.basename(filename))[0]
        self.check_command(f"hancho -w -lverbose --build.tag={stem} -C {hancho.Realpath(dir)} -f {filename}")

#    def test_basic(self) -> None:
#        for file in ["basic_compile1.hancho", "basic_compile2.hancho"]:
#            self.check_script("scripts", file)

    def test_trivial(self) -> None:
        self.check_script("scripts", "trivial.hancho")

    def test_basic_compile1(self) -> None:
        self.check_script("scripts", "basic_compile1.hancho")

    def test_basic_compile2(self) -> None:
        self.check_script("scripts", "basic_compile2.hancho")

    def test_arbitrary_flags(self) -> None:
        file = hancho.Realpath("scripts/arbitrary_flags.hancho")
        dir  = hancho.Realpath("scripts")
        stem = os.path.splitext(os.path.basename(file))[0]
        self.check_command(f"hancho -w -lverbose --build.tag={stem} -C {dir} -f {file} --hello.flag.world=hello")

# FIXME broken
#    def _test_inline_script(self):
#        # Load a tiny test script.
#
#        env = hancho.env
#        parent_script = env.script
#
#        script_path = os.path.join(os.getcwd(), "fake_script.hancho")
#        source = textwrap.dedent("""
#        foo_in_script = [1, 2, 3]
#        """)
#
#        child_params = Dict(
#            path = script_path,
#            root = os.path.dirname(script_path),
#            is_repo = True,
#            blarp = 1234
#        )
#
#        script = load_script(
#            env,
#            parent=parent_script,
#            #child_params=child_params,
#            source=source
#        )
#
#        #with hancho.cv_script.enter(script):
#
#            # Expanding 'Task' should read from hancho.py
#            #self.assertEqual(hancho.Task, Dict().expand("{Task}"))
#
#            # Expanding 'blarp' should read from the options passed into the script
#            #self.assertEqual(1234, Dict().expand("{blarp}"))
#
#            # Expanding 'foo_in_script' should read from the script module...
#            #self.assertEqual([1, 2, 3], Dict().expand("{foo_in_script}"))
#
#        # but not after we've left the script context.
#
#        #self.assertEqual("{foo_in_script}", Dict().expand("{foo_in_script}"))
#        #self.assertEqual("{blarp}", Dict().expand("{blarp}"))
#        self.assertIsNotNone(script)

# --------------------------------------------------------------------------------------------------
