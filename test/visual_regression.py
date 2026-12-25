# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow>=11", "numpy>=2"]
# ///
"""视觉回归检查器的离线样例, 不启动桌面或 CLI."""
import runpy, sys, unittest
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools/check'))
import visual as v
from vision import simulate, separation


class VisualChecks(unittest.TestCase):
    def test_white_area_increases_load_and_triggers_regression(self):
        dark = np.full((120, 160, 3), 32, dtype=np.uint8)
        large = dark.copy()
        large[:60] = 255
        before, _ = v.measure(dark, (32/255,) * 3)
        after, _ = v.measure(large, (32/255,) * 3)
        self.assertGreater(after['load'], before['load'])
        self.assertEqual(after['percentiles'][2], 1)
        self.assertEqual(v.compare(dark, dark, before, before)['flags'], [])
        result = v.compare(dark, large, before, after)
        self.assertEqual(result['changed'], .5)
        self.assertIn('亮度跨度扩大', result['flags'])
        self.assertIn('大色块负荷上升', result['flags'])
        with self.assertRaises(ValueError):
            v.compare(dark, large[1:], before, after)

    def test_simulation_uses_linear_light_and_distinguishes_models(self):
        red, green = (1., 0., 0.), (0., 1., 0.)
        self.assertAlmostEqual(simulate(red, 'protanomaly')[0], .4266, places=3)
        self.assertEqual(len({simulate(red, mode) for mode in v.MATRICES}), 3)
        self.assertEqual(separation(red, red), 0)
        self.assertLess(separation(red, green), v.de2000(red, green))

    def test_pixel_probe_uses_composited_selection_and_detects_missing_color(self):
        black = (0.,) * 3
        theme = dict(bg=black, colors={'editor.selectionBackground': '#FFFFFF80'})
        selection = np.full((12, 20, 3), 128, dtype=np.uint8)
        key, probe = v.selection_probe(theme, selection)
        self.assertEqual(key, 'editor.selectionBackground')
        self.assertEqual(probe['delta'], 0)
        self.assertEqual(v.selection_probe(theme, selection // 2)[0], 'editor.inactiveSelectionBackground')
        self.assertGreater(v.selection_probe(theme, selection + 100)[1]['delta'], 3)

    def test_replay_allows_colors_but_not_window_or_clipboard_commands(self):
        lines = runpy.run_path(str(v.ROOT / 'tools/shoot/visual.py'))['safe_lines']
        sample = '\033[38;2;20;40;90m test \033[0m'
        self.assertEqual(lines(sample), [sample])
        for text in ('\033]52;c;test\a', '\033[2J', '\x9b1m', 'x\n' * 7):
            with self.assertRaises(ValueError):
                lines(text)


if __name__ == '__main__':
    unittest.main()
