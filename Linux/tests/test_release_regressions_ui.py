"""Run offscreen Qt cases separately from the network tests' QCoreApplication."""
import os, subprocess, sys, unittest
from pathlib import Path


@unittest.skipUnless(sys.platform == 'linux', 'Native Linux Qt controls required')
class ReleaseRegressions(unittest.TestCase):
    def test_stop_reporting_menu_and_sensor_regressions(self):
        result = subprocess.run([sys.executable, str(Path(__file__).with_name('release_regressions_ui_check.py'))],
                                env={**os.environ, 'QT_QPA_PLATFORM': 'offscreen', 'PYTHONDONTWRITEBYTECODE': '1'},
                                capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + '\n' + result.stderr)
        print(result.stdout, end='')
