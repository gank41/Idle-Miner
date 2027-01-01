"""Linux Qt regressions. Temporary homes, synthetic balances, no transport or engine."""
import gc, os, sys, tempfile, time, unittest
from pathlib import Path
from unittest.mock import Mock, patch

home = tempfile.TemporaryDirectory(prefix='idle-qt-regressions-')
os.environ['HOME'] = home.name
os.environ['IDLE_MINER_STATE'] = str(Path(home.name) / 'state')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PySide6.QtCore import QCoreApplication, QEvent, QTimer
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QApplication, QCheckBox, QDialog, QDialogButtonBox, QLabel, QMenu
import app, updates
from core import Environment, validated
from coordination import SettingsStore

qt = QApplication([])
qt.setQuitOnLastWindowClosed(False)


def flush():
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    qt.processEvents()
    gc.collect()


class LinuxRegressions(unittest.TestCase):
    def setUp(self):
        self.directory = Path(home.name) / self._testMethodName
        self.directory.mkdir()
        app.STATE = self.directory / 'state'
        store = SettingsStore(app.STATE)
        baseline = store.load()
        edited = validated(baseline)
        edited['coin'] = 'BTC'
        edited['wallets'].update(BTC='1BoatSLRHtKNngkdXEeobR76b53LETtpyT',
                                 LTC='LKDyUEtTR1HXamkiEphisSiBJu6o3ZPE34')
        store.save(edited, baseline)
        self.windows = []
        self.engine = self.stub('app.Window.start_engine')
        self.transport = self.stub('network.get', side_effect=AssertionError('unexpected network'))
        self.sample = self.stub('app.Sensors.sample', return_value=Environment(on_ac=False))
        self.main = self.window('default')

    def stub(self, name, **kwargs):
        stub = patch(name, **kwargs)
        result = stub.start()
        self.addCleanup(stub.stop)
        return result

    def window(self, profile):
        window = app.Window(offline_test=True, profile=profile)
        window.timer.stop()
        window.automatic_timer.stop()
        window.sensors.available_bytes = 8 * 1024**3
        self.windows.append(window)
        return window

    def tearDown(self):
        for window in self.windows:
            window.update_preparing = False
            window.quit()
        flush()
        self.transport.assert_not_called()
        self.engine.assert_not_called()

    def receipt(self, approved=None, legacy=False):
        root = self.directory / 'fixture'
        root.mkdir()
        (root / 'core.py').write_text("VERSION = '1.9.6'\nBUILD = 18\n")
        rows = [dict(profile=profile, coin=coin, pid=os.getpid(), nonce=str(i)*32)
                for i, (profile, coin) in enumerate([('default', 'BTC'), ('LTC', 'LTC')], 1)]
        token = updates.begin_resume(app.STATE, root, '1.9.6', 18, app.VERSION, app.BUILD,
                                     rows, 'default', approved)
        for row in rows:
            self.assertTrue(updates.acknowledge_resume(app.STATE, root, token, **row, enabled=True))
        plan = updates.finalize_resume(app.STATE, root, token, timeout=0)
        (root / 'core.py').write_text(f'VERSION = {app.VERSION!r}\nBUILD = {app.BUILD}\n')
        receipt = updates.publish_resume(app.STATE, root, plan)
        if legacy:
            del receipt['requested']
            updates.write_private(updates.receipt_path(app.STATE, token), receipt)
        return root, token

    def test_stop_between_launcher_and_late_legacy_peer(self):
        w = self.main
        original = w.store.path.read_bytes()
        root, token = self.receipt(legacy=True)
        with patch.object(app, 'ROOT', root), patch('app.subprocess.Popen') as launch:
            w.apply_startup(['--resume-update=' + token])
            self.assertTrue(w.enabled)
            self.assertIn('battery', w.state_label.text())
            args = launch.call_args.args[0]
        w.stop_all()
        peer = self.window('LTC')
        with patch.object(app, 'ROOT', root):
            peer.apply_startup(args)
        self.assertFalse(w.enabled or peer.enabled)
        self.assertFalse(updates.receipt_path(app.STATE, token).exists())
        self.assertEqual(w.store.path.read_bytes(), original)
        peer.start()
        self.assertTrue(peer.enabled, 'A later explicit Start is allowed')

    def test_stop_during_preparation_covers_both_launcher_and_peer(self):
        w = self.main
        w.start()
        w.update_release = {'version': '2.0'}
        w.update_install = Mock()
        with patch('app.threading.Thread'):
            w.install_update()
        self.assertTrue(w.update_preparing)
        w.stop_all()
        root, token = self.receipt(w.update_requested)
        w.update_preparing = False
        peer = self.window('LTC')
        with patch.object(app, 'ROOT', root), patch('app.subprocess.Popen') as launch:
            w.apply_startup(['--resume-update=' + token])
            peer.apply_startup(launch.call_args.args[0])
        self.assertFalse(w.enabled or peer.enabled)

    def test_stop_before_approval_and_cancelled_preparation(self):
        w = self.main
        w.start()
        w.stop_all()
        row = dict(profile=w.profile, coin='BTC', pid=os.getpid(), nonce=w.shared_tray.nonce)
        token = updates.begin_resume(app.STATE, app.ROOT, app.VERSION, app.BUILD, '2.0', 99, [row], w.profile)
        self.assertTrue(w.acknowledge_update(token))
        self.assertFalse(updates.finalize_resume(app.STATE, app.ROOT, token, timeout=0)['targets'][0]['enabled'])
        updates.discard_resume(app.STATE, token)
        w.start()
        w.update_preparing = True
        w.stop_all()
        w.update_cancel.set()
        workspace = self.directory / 'cancel'
        workspace.mkdir()
        with patch('app.subprocess.Popen') as launch:
            w.update_prepared(dict(workspace=str(workspace)))
            launch.assert_not_called()
        self.assertFalse(w.enabled or w.quitting or w.update_preparing or workspace.exists())

    def test_stop_cancels_login_child_and_pending_switch(self):
        w = self.main
        requested = time.time()
        with patch('app.subprocess.Popen') as launch:
            w.open_currency('LTC', login_requested=requested)
        w.stop_all()
        peer = self.window('LTC')
        peer.apply_startup(launch.call_args.args[0])
        self.assertFalse(peer.enabled)
        peer.start()
        peer.proc = Mock()
        peer.switch_currency('BTC')
        self.assertTrue(peer.pending_resume)
        # Simulate the interval before a peer receives its ordinary Stop command.
        w.shared_tray.record_stop_all()
        peer.proc = None
        peer.finish_switch()
        self.assertFalse(peer.enabled or peer.pending_resume)

    def test_stop_during_a_modal_command_and_an_automatic_pause(self):
        w, peer = self.main, self.window('LTC')
        target = w.shared_tray.snapshots()['LTC']
        for command in ('settings', 'start_configured', 'boost:15'):
            self.assertTrue(w.shared_tray.send(target, command))
        with patch.object(peer, 'settings_dialog', side_effect=w.shared_tray.record_stop_all):
            peer.tick()
        self.assertFalse(peer.enabled or peer.boost_until)
        peer.start()
        self.assertTrue(peer.enabled and not peer.desired)
        w.shared_tray.record_stop_all()
        self.sample.return_value = Environment(on_ac=True)
        peer.tick()
        self.assertFalse(peer.enabled or peer.desired)

    def test_stop_after_sampling_and_quota_grant_releases_unused_capacity(self):
        w, peer = self.main, self.window('LTC')

        def cancelled_sample(*args):
            w.shared_tray.record_stop_all()
            return Environment(on_ac=True, cores=8)

        self.sample.side_effect = cancelled_sample
        peer.start()
        self.engine.assert_not_called()
        self.assertFalse(peer.enabled or peer.desired or peer.coordinator.data['reserved'])
        self.sample.side_effect = None
        self.sample.return_value = Environment(on_ac=True, idle=True, idle_known=True, cores=8)
        update = peer.coordinator.update

        def cancelled_grant(coin, request, budget, cores):
            grant = update(coin, request, budget, cores)
            if grant:
                w.shared_tray.record_stop_all()
            return grant

        with patch.object(peer.coordinator, 'update', side_effect=cancelled_grant):
            peer.start()
            self.engine.assert_not_called()
            self.assertFalse(peer.enabled or peer.desired or peer.coordinator.data['reserved'])
            # A running one-thread worker must retain only its actual quota until reap.
            peer.proc = Mock()
            peer.enabled = peer.engine_ready = True
            peer.current_threads = 1
            peer.session_requested = time.time()
            peer.coordinator.reserve(1)
            with patch.object(peer, 'change_threads') as change:
                peer.tick()
                change.assert_not_called()
            peer.proc.terminate.assert_called_once()
            self.assertEqual(peer.coordinator.data['reserved'], 1)
            peer.cleanup_engine()

    def test_missed_off_on_invalidates_old_reply_balance_and_active_tray_error(self):
        w, peer = self.main, self.window('LTC')
        pool = dict(balance=1.23, paid=.01, rewards=.02, payment_threshold=2,
                    payable=.1, auto=False, issue=True)
        peer.network_result(dict(key=peer.net_key, price=65, pool=pool, errors=[]))
        peer.proc = Mock()
        peer.enabled = peer.engine_ready = True
        peer.current_threads = 1
        peer.work.connected = True
        peer.work.rate = 17
        peer.work.updated = app.now()
        self.sample.return_value = Environment(on_ac=True, cores=8)
        peer.tick()
        self.assertIn('payout issue', peer.health.text())
        key = peer.net_key
        peer.net_busy = True
        base = w.store.load()
        for enabled in (False, True):
            base = w.store.save(dict(base, pool_stats=enabled), base)
            w.refresh_settings()
            w.rebuild_tray_menu()
            text = ' '.join(action.text() for action in w.currency_menus['LTC'].actions())
            self.assertIn('Mining is working', text)
            self.assertNotIn('payout issue', text)
            self.assertNotIn('1.23000000', text)
            self.assertIn('awaiting confirmation' if enabled else 'Pool earnings disabled', text)
        # The suspended worker has not polled since before the two saves.
        peer.network_result(dict(key=key, price=999, pool=pool, errors=['Old pool error']))
        self.assertNotEqual(peer.net_key, key)
        self.assertIsNone(peer.pool)
        self.assertEqual(peer.quote, 65)
        self.assertFalse(peer.net_busy or peer.pool_at or peer.net_error)
        self.assertNotIn('payout issue', peer.health.text())
        self.assertIn('awaiting confirmation', peer.money.text())
        peer.network_result(dict(key=peer.net_key, price=68, pool=dict(pool, balance=.5, issue=False), errors=[]))
        self.assertIn('0.50000000', peer.money.text())
        peer.cleanup_engine()

    def test_reporting_switch_clears_both_windows_and_rejects_late_balance(self):
        w, peer = self.main, self.window('LTC')
        pool = dict(balance=1.23, paid=.01, rewards=.02, payment_threshold=2,
                    payable=.1, auto=False, issue=True)
        for window in (w, peer):
            window.network_result(dict(key=window.net_key, price=65, pool=pool, errors=[]))
            window.tick()
            self.assertIn('1.23000000', window.money.text())
            self.assertTrue(window.net_error)
            window.net_busy = True
        key = peer.net_key
        failures = []

        def save_without_pool():
            dialog = QApplication.activeModalWidget()
            try:
                stats = next(box for box in dialog.findChildren(QCheckBox) if box.text().startswith('Read earnings'))
                stats.setChecked(False)
                dialog.findChild(QDialogButtonBox).accepted.emit()
            except BaseException as exc:
                failures.append(exc)
                dialog.reject()

        QTimer.singleShot(0, save_without_pool)
        w.settings_dialog()
        self.assertFalse(failures, failures)
        w.rebuild_tray_menu()
        self.assertFalse(any('1.23000000' in action.text() for action in w.currency_menus['LTC'].actions()))
        # The stale callback races the normal settings poll.
        peer.network_result(dict(key=key, price=999, pool=pool, errors=['Old pool error']))
        for window in (w, peer):
            self.assertIsNone(window.pool)
            self.assertFalse(window.net_busy or window.net_error or window.pool_at)
            self.assertEqual(window.quote, 65)
            self.assertIn('Pool earnings disabled', window.money.text())
            self.assertNotIn('1.23000000', window.money.text())
        peer.network_result(dict(key=peer.net_key, price=67, pool=None, errors=[]))
        self.assertEqual(peer.quote, 67)
        self.assertIsNone(peer.pool)
        peer.tick()
        self.assertIn('Pool earnings disabled', w.shared_tray.snapshots()['LTC']['money'])
        base = w.store.load()
        w.store.save(dict(base, pool_stats=True), base)
        peer.refresh_settings()
        peer.network_result(dict(key=key, price=999, pool=pool, errors=[]))
        self.assertIsNone(peer.pool)
        self.assertEqual(peer.quote, 67)
        self.assertIn('awaiting confirmation', peer.money.text())
        peer.network_result(dict(key=peer.net_key, price=68, pool=dict(pool, balance=.5, issue=False), errors=[]))
        self.assertIn('0.50000000', peer.money.text())

    def test_tray_and_dialog_counts_stay_bounded_and_controls_still_route(self):
        w, peer = self.main, self.window('LTC')
        w.rebuild_tray_menu()
        ltc = w.currency_menus['LTC']

        def counts():
            flush()
            return (len(w.tray_menu.findChildren(QMenu)), len(w.tray_menu.findChildren(QAction)),
                    len(w.findChildren(QDialog)), len(w.findChildren(QTimer)), len(w.findChildren(QMenu)))

        before = counts()
        for i in range(250):
            if i % 25 == 0:
                w.tick()
                peer.tick()
            w.rebuild_tray_menu()
            w.populate_currency(ltc, 'LTC')
        self.assertIs(ltc, w.currency_menus['LTC'])
        class NonBlockingMenu(QMenu):
            def exec(self, *args):
                return None

        with patch.object(QDialog, 'exec', return_value=0), patch.object(app, 'QMenu', NonBlockingMenu), \
                patch('app.check_async', side_effect=lambda callback: callback(dict(error='offline'))):
            for _ in range(20):
                w.settings_dialog()
                w.about()
                w.choose_boost()
                w.update_last = -1000
                w.check_updates()
                w.update_dialog.close()
        after = counts()
        print('Qt objects (tray menus/actions, dialogs, timers, window menus):', before, '->', after)
        self.assertEqual(before, after)
        peer.tick()
        w.populate_currency(ltc, 'LTC')
        boost = next(a.menu() for a in ltc.actions() if a.text() == 'Boost Mining')
        next(a for a in boost.actions() if a.text() == '15 Min').trigger()
        peer.tick()
        self.assertTrue(peer.enabled and 890 < peer.boost_until - app.now() <= 900)
        next(a for a in ltc.actions() if a.text() == 'Stop Mining').trigger()
        peer.tick()
        self.assertFalse(peer.enabled or peer.boost_until or w.enabled)

    def test_stopped_sampling_keeps_commands_and_active_safeguards_live(self):
        w, peer = self.main, self.window('LTC')
        self.sample.reset_mock()
        with patch.object(w.graph, 'update') as paint, patch.object(w.state_label, 'setText') as state:
            for _ in range(15):
                w.tick()
            paint.assert_not_called()
            state.assert_not_called()
        self.sample.assert_not_called()
        self.assertTrue(peer.shared_tray.send(w.shared_tray.snapshots()['BTC'], 'show_log'))
        w.tick()
        self.assertEqual(w.tabs.currentIndex(), 1)
        self.sample.assert_not_called()
        w.sample_again = 0
        self.sample.return_value = Environment(on_ac=True)
        w.tick()
        self.assertEqual(self.sample.call_count, 1)
        self.sample.return_value = Environment(on_ac=False)
        w.start()
        self.assertEqual(self.sample.call_count, 2)
        self.assertTrue(w.enabled and not w.desired)
        for i, environment in enumerate((Environment(on_ac=False), Environment(hot=True), Environment(memory_low=True)), 3):
            self.sample.return_value = environment
            w.tick()
            self.assertEqual(self.sample.call_count, i)
            self.assertTrue(w.enabled and not w.desired)
        w.stop()
        w.benchmark()
        self.assertFalse(w.benchmark_until)
        self.assertEqual(self.sample.call_count, 6)
        print('15 stopped ticks: 0 new samples. Fresh start, pause and benchmark checks passed.')

    def test_about_preserves_byline_and_copyright(self):
        labels = []

        def capture():
            dialog = QApplication.activeModalWidget()
            labels.extend(label.text() for label in dialog.findChildren(QLabel))
            dialog.reject()

        QTimer.singleShot(0, capture)
        self.main.about()
        self.assertIn('By Jeffry Zander', labels)
        self.assertIn('© 2026–2027 Jeffry Zander', labels)
        self.assertTrue(any(t.startswith(f'Version {app.VERSION} ({app.BUILD})') for t in labels))


if __name__ == '__main__':
    try:
        unittest.main(verbosity=2)
    finally:
        home.cleanup()
