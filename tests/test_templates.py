import sys
import unittest

import hancho
from hancho import Dict

# --------------------------------------------------------------------------------------------------

class TestTemplates(unittest.TestCase):

    def setUp(self) -> None:
        # Always wipe the build dir before a test, but make sure we're in the right dir.
        args = [
            f"--project.file={__file__}",
            "--log.level=critical"
        ]
        hancho.init(args, sys.stdout)

    def test_basic_eval(self) -> None:
        d = hancho.Dict(a = 1, b = 2)
        self.assertEqual('a',    d.expand("a"))
        self.assertEqual('b',    d.expand("b"))
        self.assertEqual(1,      d.expand("{a}"))
        self.assertEqual(2,      d.expand("{b}"))
        self.assertEqual('1212', d.expand("{a}{b}{a}{b}"))
        self.assertEqual(1212,   d.expand("{{a}{b}{a}{b}}"))
        self.assertEqual("",     d.expand(""))

#        # Non-strings are not modified by expand()
#        class Dummy:
#            pass
#
#        bad_types = [None, [], {}, (1,2,3), {1,2,3}, object(), Dummy()]
#        for b in bad_types:
#            with self.assertRaises(TypeError):
#                d.expand(b)

    def test_tagged_vs_untagged(self) -> None:
        """
        Expansion should continue inside a class tagged with hancho.Scope and should _not_ continue
        in an unmarked class.
        """
        class Tagged(hancho.Scope):
            def __init__(self) -> None:
                self.bar = 1
                self.baz = "{bar}"

        class Untagged:
            def __init__(self) -> None:
                self.bar = 1
                self.baz = "{bar}"

        dict1 = Dict(val = Tagged())
        dict2 = Dict(val = Untagged())

        result1 = hancho.Expander(dict1).expand("{val.baz}")
        result2 = hancho.Expander(dict2).expand("{val.baz}")

        self.assertEqual(result1, 1)
        self.assertEqual(result2, "{bar}")

    def test_expand_blank(self) -> None:
        """The ___ missing-value placeholder should cause expansion to fail."""
        d = hancho.Dict(a = 1, b = hancho.___)
        self.assertEqual(
            "hello 1 this is {b} calling.",
            d.expand("hello {a} this is {b} calling.")
        )

    def test_macro_to_fixed_point(self) -> None:
        d = hancho.Dict(a = "{b}", b = "{c}", c = "{d}")
        self.assertEqual("{d}", d.expand("{a}"))

    def test_expand_dict(self) -> None:
        d = hancho.Dict(a = hancho.Dict(foo = 1, bar = 2, baz = "x{foo}x{bar}x"))
        self.assertEqual(
            d.expand(">{a}<"),
            ">1 2 x{foo}x{bar}x<"
        )

        d = hancho.Dict(a = hancho.Dict(foo = 1, bar = 2, baz = "x{foo}x{bar}x"), foo = 3, bar = 4)
        self.assertEqual(
            d.expand(">{a}<"),
            ">1 2 x3x4x<"
        )

    def test_mutual_cycle(self) -> None:
        # only macros
        d = hancho.Dict(a="{b}", b="{a}")
        with self.assertRaises(RecursionError):
            d.expand("{a}")

        # inside a template
        d = hancho.Dict(foo="foo", x="{y}", y="{x}")
        with self.assertRaises(RecursionError):
            d.expand("echo {foo} {x} {foo}")

    def test_self_cycle(self) -> None:
        # only macro
        d = hancho.Dict(a = "{a}")
        with self.assertRaises(RecursionError):
            d.expand("{a}")

        # inside a template
        d = hancho.Dict(a = "x{a}")
        with self.assertRaises(RecursionError):
            d.expand("{a}")

    def test_expand_big_array(self) -> None:
        count = hancho.Expander.MAX_EVALS - 1
        d = hancho.Dict(name = "prefix")

        d.big_array = [f"{{name}}_{i:04d}" for i in range(count)]

        expanded = d.expand("hello {big_array}")
        expected = " ".join(["hello", *(f"prefix_{i:04d}" for i in range(count))])
        self.assertEqual(expanded, expected)

        with self.assertRaises(RecursionError):
            count = hancho.Expander.MAX_EVALS
            d.big_array = [f"{{name}}_{i:04d}" for i in range(count)]
            expanded = d.expand("hello {big_array}")

    def test_expand_long_chain_good(self) -> None:
        def make_dict(links : int) -> hancho.Dict:
            d = hancho.Dict()
            for i in range(links):
                key = f"k{i}"
                val = f"{{k{i+1}}}"
                d[key] = val
            d[f"k{links}"] = "sentinel"
            return d

        chain = make_dict(hancho.Expander.MAX_DEPTH-1)
        self.assertEqual("sentinel", chain.expand("{k0}"))

    def test_expand_long_chain_bad(self) -> None:
        def make_dict(links : int) -> hancho.Dict:
            d = hancho.Dict()

            for i in range(links):
                key = f"k{i}"
                val = f"{{k{i+1}}}"
                d[key] = val
            d[f"k{links}"] = "sentinel"
            return d

        chain = make_dict(hancho.Expander.MAX_DEPTH)
        with self.assertRaises(RecursionError):
            self.assertEqual("sentinel", chain.expand("{k0}"))

    def test_expand_giant_string(self) -> None:
        def expand_string(count : int) -> str:
            d = hancho.Dict(name = "foo")
            chunks = [f">{{name}}_{i:02d}<" for i in range(count)]
            giant_string = " ".join(chunks)
            return d.expand(giant_string)

        # MAX_EVALS should pass, MAX_EVALS+1 should fail.
        result = expand_string(hancho.Expander.MAX_EVALS)
        self.assertTrue(f">foo_{hancho.Expander.MAX_EVALS // 2:02d}<" in result) #type:ignore

        with self.assertRaises(RecursionError):
            result = expand_string(hancho.Expander.MAX_EVALS + 1)

    def test_user_recursion(self) -> None:
        # A user function that generates a RecursionError that's used inside a template should
        # propagate the error.
        def recursive() -> None:
            return recursive()
        d = hancho.Dict(func = recursive)
        with self.assertRaises(RecursionError):
            d.expand("{func()}")

    def test_macro_evals_to_collection(self) -> None:
        # If we expand a macro (_not_ a template) that evals to a collection, we should receive
        # a reference to the collection and not a copy.
        d = hancho.Dict(a=["{b}","{b}"], b="x")
        e = d.expand("{a}")
        self.assertIs(e, d.a)

        # If we expand a template that references a collection, we should get a string that also
        # expands and stringizes the contents of the collection.
        d = hancho.Dict(a=["{b}","{b}"], b="x")
        e = d.expand("hello {a}")
        self.assertEqual(e, "hello x x")


    def test_template_expands_to_template(self) -> None:
        d = hancho.Dict(
            a = "{foo}{bar}{baz}",

            foo = "Hello {",
            bar = "blep",
            baz = "} World!",
            blep = "Template",
        )
        self.assertEqual("Hello Template World!", d.expand("{a}"))

    def test_template_to_macro(self) -> None:
        # template expands to macro, macro refers to something in up, thing in up is a template -
        # second template should expand in up, not top
        # FIXME
        pass

    def test_macro_to_template(self) -> None:
        # macro refers to something in up, thing in up is a template, template produces a macro -
        # the second macro should eval in up, not top
        # FIXME
        pass

    def test_macro_passthrough(self) -> None:
        _number = 42
        _text="hello world"
        _func = lambda x : x + 1  # noqa: E731
        _tuple = (_number, _text, _func)
        _list = [1, 2, 3]
        _map = hancho.Dict({"1" : _number, "2" : _text, "3" : _func})
        d = hancho.Dict(x_number = _number, x_text = _text, x_func = _func, x_tuple = _tuple, x_list = _list, x_map = _map)

        self.assertEqual(_number, d.expand("{x_number}"))
        self.assertEqual(_text,   d.expand("{x_text}"))
        self.assertEqual(_func,   d.expand("{x_func}"))
        self.assertEqual(_tuple,  d.expand("{x_tuple}"))
        self.assertEqual(_list,   d.expand("{x_list}"))

        ex_map = d.expand("{x_map}")
        self.assertEqual(hancho.Dict, type(ex_map))
        #print(_map)

        #self.assertEqual(_map.__dict__,    d.expand("{x_map}"))

    def test_read_nested_c_first(self) -> None:
        # Reading a field from a nested Dict should read the _innermost_ 'c', as it is expanded in
        # the nested context.
        d = hancho.Dict(a = hancho.Dict(b = "{c}", c = 10), c = 20)
        result = d.expand("{a.b}")
        self.assertEqual(result, 10)

    def test_TEFINAE(self) -> None:
        # TEFINAE - Text Expansion Failure Is Not An Error
        d = hancho.Dict(a = 1)
        self.assertEqual("{missing}", d.expand("{missing}"))
        self.assertEqual("1 {missing}", d.expand("{a} {missing}"))
        self.assertEqual("{a + missing}", d.expand("{a + missing}"))

    def test_template_nones(self) -> None:
        # Nones should turn into empty strings
        d = hancho.Dict(a = None, b = "x{a}y")
        self.assertEqual(d.expand("{a}"), None)
        self.assertEqual(d.expand("{b}"), 'xy')

    def test_flatten_lists(self) -> None:
        # Lists should be flattened before joining with spaces
        d = hancho.Dict(flags = [[['a'], 'b'], 'c', 'd', ['e', 'f']])
        self.assertEqual('flags', d.expand("flags"))
        self.assertEqual([[['a'], 'b'], 'c', 'd', ['e', 'f']], d.expand("{flags}"))
        self.assertEqual("flags = 'a b c d e f'", d.expand("flags = '{flags}'"))

    def test_templates_with_escaped_char_proxies(self) -> None:
        # Testing escape sequences in templates is annoying. Double-check that we can use proxies
        # to build strings with escape sequences.
        d = hancho.Dict(a=1, bs="\\", lb="{", rb="}")
        self.assertEqual(d.expand(r"{lb}a{rb}"), 1)
        self.assertEqual(d.expand(r"{bs}{lb}a{bs}{rb}"), r"\{a\}")

    def test_expand_failed_to_terminate1(self) -> None:
        # Single recursion
        with self.assertRaises(RecursionError):
            bad_dict = hancho.Dict(flarp="asdf {flarp}")
            bad_dict.expand("{flarp}")

    def test_expand_failed_to_terminate2(self) -> None:
        # Double recursion
        with self.assertRaises(RecursionError):
            bad_dict = hancho.Dict(foo="asdf {bar}", bar="qwer {foo}")
            bad_dict.expand("{foo}")

    def test_expand_failed_to_terminate3(self) -> None:
        # Recursion through 'subthing.foo', which can't be evaluated in 'subthing' and gets re-evaluated
        # in 'bad_dict'
        with self.assertRaises(RecursionError):
            subthing = hancho.Dict(foo="{subthing.foo} x")
            bad_dict = hancho.Dict(command="{subthing.foo}", subthing=subthing)
            bad_dict.expand("{command}")

#    def test_expand_nested_list(self) -> None:
#        d = hancho.Dict(a = 1, b = 2, c = 3)
#        v = ['a', ['b', ['c', ['{a}{b}{c}'], '{a}+{b}+{c}']]]
#
#        r = hancho.Expander(d).xip(v)
#
#        self.assertEqual(r, ['a', ['b', ['c', ['123'], '1+2+3']]])

    def test_multi_eval(self) -> None:
        d = hancho.Dict(
            a = "'  test_mul",
            b = "ti_eval   '.strip() ",
            c = "{a}{b}",
            test_multi_eval = "it works!"
        )

        self.assertEqual(d.expand("c"),         "c")
        self.assertEqual(d.expand("{c}"),       "'  test_multi_eval   '.strip() ")
        self.assertEqual(d.expand("{{c}}"),     "test_multi_eval")
        self.assertEqual(d.expand("{{{c}}}"),   "it works!")
        self.assertEqual(d.expand("{{{{c}}}}"), "{it works!}")

    def test_embedded_eval(self) -> None:
        d = hancho.Dict(foo = "1 + 1", bar = "{baz}", baz = "2 + 2")
        self.assertEqual('1 + 1', d.expand("{foo}"))
        self.assertEqual('1 + 1 2 + 2', d.expand("{foo} {bar}"))
        d = hancho.Dict(foo = "1 + 1", bar = "{baz}", baz = "\"2 + 2\"")
        self.assertEqual('1 + 1', d.expand("{foo}"))
        self.assertEqual('\"2 + 2\"', d.expand("{bar}"))
        self.assertEqual('1 + 1 \"2 + 2\"', d.expand("{foo} {bar}"))

#    # FIXME broken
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
