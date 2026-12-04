import os
import unittest
from typing import Any

#import hancho
from hancho import Dict

# FIXME test fill()

# --------------------------------------------------------------------------------------------------

class TestDict(unittest.TestCase):
    def setUp(self, *args : Any) -> None:
        os.chdir(os.path.dirname(__file__))

    def test_basic_access(self) -> None:
        asdf = {"a": 1, "b": 2}

        d = Dict(asdf)
        self.assertEqual(d.a, 1)
        self.assertEqual(d["b"], 2)

        d = Dict({"a": 1}, {"b": 2})
        self.assertEqual(d.a, 1)
        self.assertEqual(d["b"], 2)

        d = Dict(a = 1, b = 2)
        self.assertEqual(d.a, 1)
        self.assertEqual(d["b"], 2)

        with self.assertRaises(AttributeError):
            _ = d.missing
        with self.assertRaises(KeyError):
            _ = d["missing"]

    def test_merge_rightmost_wins(self) -> None:
        d1 = {"a": 1, "b": 2}
        d2 = {"b": 3, "c": 4}
        merged = Dict(d1, d2)
        self.assertEqual(merged.a, 1)
        self.assertEqual(merged.b, 3)
        self.assertEqual(merged.c, 4)

    def test_merge_Dicts(self) -> None:
        d1 = Dict(a = 1, b = 2)
        d2 = Dict(b = 3, c = 4)
        merged = Dict(d1, d2)
        self.assertEqual(merged.a, 1)
        self.assertEqual(merged.b, 3)
        self.assertEqual(merged.c, 4)

    def test_recursive_update(self) -> None:
        d1 = {"a": {"x": 1, "y": 2}}
        d2 = {"a": {"y": 3, "z": 4}}

        d3 = Dict()
        d3.update(d1)
        d3.update(d2)

        self.assertIsInstance(d3, Dict)
        self.assertIsInstance(d3['a'], dict)

        self.assertEqual(d3['a']['x'], 1)
        self.assertEqual(d3['a']['y'], 3)
        self.assertEqual(d3['a']['z'], 4)

    def test_basic_merging(self) -> None:
        # Basic merging should work
        r = Dict()
        self.assertEqual(0, len(r))
        r = Dict({}, {}, {})
        self.assertEqual(0, len(r))
        r = Dict({}, {"bar": None})
        self.assertEqual(1, len(r))
        self.assertEqual(None, r.bar)

        r = Dict({}, {"bar" : 3})
        self.assertEqual(1, len(r))
        self.assertEqual(3, r.bar)

    def test_right_overrides_left(self) -> None:
        # Right side should always override left side if right val is not None
        a = Dict({"bar": None}, {"bar": 3})
        self.assertEqual(3, a.bar)
        b = Dict({"bar": 2}, {"bar": 3})
        self.assertEqual(3, b.bar)
        c = Dict({"bar": 4}, {"bar": None})
        self.assertEqual(4, c.bar)

    def test_none_doesnt_override(self) -> None:
        # Right side should _not_ override left side if its val is None
        r = Dict({"bar": 2}, {"bar": None})
        self.assertEqual(2, r.bar)
        r = Dict({'a': 1}, a = None)
        self.assertEqual(1, r.a)
        r = sorted(Dict({'a': 1}, b = 2, c = 3).items())
        self.assertEqual([('a', 1), ('b', 2), ('c', 3)], r)

    def test_empty_dict_doesnt_override(self) -> None:
        # Empty right side should not clobber left side
        d = Dict({"bar": 2}, {})
        self.assertEqual(1, len(d))
        self.assertEqual(2, d.bar)

    def test_fork(self) -> None:
        """
        Forking a dict should _not_ change the original.
        Internal dicts and lists should be
        forked as well.
        """
        dict1 = Dict(flags=Dict(foo = 1, bar=2, baz = 3))
        dict2 = dict1.fork(flags=Dict(bar = 4, baz = 5, qux = 6))
        self.assertEqual(dict1, {'flags': {'foo': 1, 'bar': 2, 'baz': 3}})
        self.assertEqual(dict2, {'flags': {'bar': 4, 'baz': 5, 'foo': 1, 'qux': 6}})

        dict3 = Dict(a = [1, 2, 3], b = {"a":4, "b":5, "c":6})
        dict4 = dict3.fork(c = 999)
        dict5 = dict3.fork(a = [4, 5, 6])
        self.assertIs(dict3.a, dict4.a)
        self.assertIs(dict3.b, dict4.b)

        self.assertIsNot(dict3.a, dict5.a)
        self.assertIs(dict3.b, dict5.b)

        self.assertEqual(dict3.a, [1, 2, 3])
        self.assertEqual(dict4.a, [1, 2, 3])
        self.assertEqual(dict5.a, [1, 2, 3, 4, 5, 6])

    def test_update_cloning(self) -> None:
        """
        Merging a None on top of a container should _not_ change the container.
        """
        dict1 = Dict(foo = [1, 2, 3], bar = {"a":1, "b":2, "c":3})
        dict2 = Dict(foo = None, bar = None)

        old_foo = dict1.foo
        old_bar = dict1.bar
        dict1.update(dict2)
        self.assertIs(dict1.foo, old_foo)
        self.assertIs(dict1.bar, old_bar)

        dict3 = Dict(foo = [4], bar = {"d":4})
        dict1.update(dict3)
        self.assertIsNot(dict1.foo, old_foo)
        self.assertIsNot(dict1.bar, old_bar)
        self.assertEqual(dict1.foo, [1, 2, 3, 4])
        self.assertEqual(dict1.bar, {"a":1, "b":2, "c":3, "d":4})
