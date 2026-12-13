import sys
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch


# The resolver needs only Fusion's collection and sketch-entity interfaces.
adsk = MagicMock()
with patch.dict(sys.modules, {'adsk': adsk, 'adsk.core': adsk.core, 'adsk.fusion': adsk.fusion}):
    from lib.bosses.generator import _profile_for_circle


def collection(*items):
    return SimpleNamespace(count=len(items), item=items.__getitem__)


def loop(*entities, outer=True):
    curves = collection(*(SimpleNamespace(sketchEntity=entity) for entity in entities))
    return SimpleNamespace(isOuter=outer, profileCurves=curves)


def profile(*loops):
    return SimpleNamespace(profileLoops=collection(*loops))


class BossProfileTests(unittest.TestCase):
    def test_selects_each_disk_even_when_the_surrounding_profile_is_first(self):
        circles = [object() for _ in range(8)]
        surrounding = profile(loop(*(object() for _ in range(4))),
                              *(loop(circle, outer=False) for circle in circles))
        disks = [profile(loop(circle)) for circle in circles]
        sketch = SimpleNamespace(profiles=[surrounding, *disks])

        for circle, disk in zip(circles, disks):
            self.assertIs(_profile_for_circle(sketch, circle), disk)

    def test_rejects_split_disk_and_disk_with_hole(self):
        circle = object()
        sketch = SimpleNamespace(profiles=[profile(loop(circle, object())),
                                           profile(loop(circle), loop(object(), outer=False))])

        with self.assertRaisesRegex(RuntimeError, 'intact disk'):
            _profile_for_circle(sketch, circle)

    def test_rejects_ambiguous_disk(self):
        circle = object()
        sketch = SimpleNamespace(profiles=[profile(loop(circle)), profile(loop(circle))])

        with self.assertRaisesRegex(RuntimeError, 'More than one'):
            _profile_for_circle(sketch, circle)
