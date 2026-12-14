import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@unittest.skipUnless(sys.platform == 'linux', 'Native Linux sensors required')
class PowerTests(unittest.TestCase):
    def test_system_power_sources(self):
        from platform_linux import system_on_ac
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.assertTrue(system_on_ac(root))
            mouse = root / 'mouse'
            mouse.mkdir()
            (mouse / 'type').write_text('Battery')
            (mouse / 'scope').write_text('Device')
            (mouse / 'status').write_text('Discharging')
            self.assertTrue(system_on_ac(root))

            battery = root / 'BAT0'
            battery.mkdir()
            (battery / 'type').write_text('Battery')
            self.assertFalse(system_on_ac(root))
            (battery / 'status').write_text('Discharging')
            self.assertFalse(system_on_ac(root))
            (battery / 'status').write_text('Charging')
            self.assertTrue(system_on_ac(root))

            adapter = root / 'AC'
            adapter.mkdir()
            (adapter / 'type').write_text('Mains')
            (battery / 'status').write_text('Full')
            (adapter / 'online').write_text('0')
            self.assertFalse(system_on_ac(root))
            (adapter / 'online').write_text('1')
            self.assertTrue(system_on_ac(root))
