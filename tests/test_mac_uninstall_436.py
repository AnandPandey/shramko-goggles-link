"""#436: `goggles_link_mac.py --uninstall` removes the receiver files and starts no picture; an option the launcher and
the sender both do not know is refused before the goggles are touched. Every device call is a fake."""
import signal

import pytest

import deadman
import deploy_goggles3 as deploy
import notices
from test_mac_launcher_one_copy_sigterm import _rig, signals_restored  # noqa: F401 - the rig of the Mac launcher


def _uninstall(monkeypatch, module, calls, error=None):
    def fake(adb, log=print):
        calls.append(('uninstall',))
        if error is not None:
            raise error
        log(notices.UNINSTALL_DONE)
    monkeypatch.setattr(module.deploy, 'uninstall', fake)


def test_uninstall_removes_the_files_and_starts_no_picture(monkeypatch, capsys, signals_restored):  # noqa: F811
    module, calls = _rig(monkeypatch, ['--uninstall'])
    _uninstall(monkeypatch, module, calls)
    monkeypatch.setattr(module, 'people_note', lambda: calls.append(('note',)))
    module.main()
    assert calls == [('guard',), ('adb', 'adb'), ('service-mode',), ('uninstall',), ('guard free',)]
    out = capsys.readouterr().out
    assert 'Uninstall finished' in out and 'Streaming to the goggles' not in out


def test_uninstall_also_with_a_receiver_left_running(monkeypatch, signals_restored):  # noqa: F811
    # a receiver of a --no-restore run: the removal ends it itself (deploy_goggles3.uninstall), it is never adopted
    module, calls = _rig(monkeypatch, ['--uninstall'])
    monkeypatch.setattr(module, 'already_deployed', lambda _adb: True)
    _uninstall(monkeypatch, module, calls)
    module.main()
    assert ('uninstall',) in calls and ('stream',) not in calls and ('deploy',) not in calls


def test_the_keep_alive_is_installed_before_the_removal(monkeypatch, signals_restored):  # noqa: F811
    module, calls = _rig(monkeypatch, ['--uninstall'])
    _uninstall(monkeypatch, module, calls)
    monkeypatch.setattr(deadman, 'install', lambda *_a, **_k: calls.append(('keep-alive',)))
    module.main()
    assert calls.index(('keep-alive',)) < calls.index(('service-mode',)) < calls.index(('uninstall',))


def test_uninstall_beside_a_running_copy_touches_nothing(monkeypatch, capsys):
    module, calls = _rig(monkeypatch, ['--uninstall'], others=1)
    _uninstall(monkeypatch, module, calls)
    with pytest.raises(SystemExit) as e:
        module.main()
    assert e.value.code == module.SECOND_COPY_RC and calls == []
    assert notices.BUSY_OTHER_MODE.replace('{mode}', '--uninstall').rstrip() in capsys.readouterr().out


@pytest.mark.parametrize('error, wanted, absent', [
    (deploy.SelinuxWriteMismatch('not the value we wrote'), ['stopped for safety', 'not the value we wrote',
                                                            notices.RECOVERY], []),
    (deploy.SelinuxNoAnswer('no answer'), ['stopped for safety', 'no answer'], [notices.RECOVERY]),
    (deploy.TmpRefused('folder closed'), ['/data/local/tmp', 'folder closed'], ['report file']),        # no report file on this launcher
    (RuntimeError('Analog FPV runs on the goggles'), ['Uninstall stopped', 'Analog FPV runs on the goggles'], []),
    (deploy.UninstallFailed('some receiver files are still on the goggles'), ['still on the goggles'], []),
], ids=['selinux', 'silent', 'tmp', 'runtime', 'left'])
def test_a_failed_removal_says_why_and_is_not_a_success(monkeypatch, error, wanted, absent, signals_restored):  # noqa: F811
    module, calls = _rig(monkeypatch, ['--uninstall'])
    _uninstall(monkeypatch, module, calls, error)
    with pytest.raises(SystemExit) as e:
        module.main()
    text = str(e.value.code)
    assert all(w in text for w in wanted), text
    assert not any(a in text for a in absent), text
    assert calls[-1] == ('guard free',) and ('stream',) not in calls


@pytest.mark.parametrize('argv', [['--uninstal-all'], ['--fps', 'fast'], ['--uninstall', '--fps', '60'],
                                  ['--uninstall', '--detect']])
def test_a_wrong_option_stops_before_the_goggles(monkeypatch, capsys, argv):
    module, calls = _rig(monkeypatch, argv)
    _uninstall(monkeypatch, module, calls)
    with pytest.raises(SystemExit) as e:
        module.main()
    assert e.value.code == 2 and calls == []
    said = capsys.readouterr()
    assert said.out + said.err


def test_the_streams_own_options_still_pass(monkeypatch, signals_restored):  # noqa: F811
    module, calls = _rig(monkeypatch, ['--source', 'test', '--zoom', '1.5', '--fps', '60'])
    module.main()
    assert ('stream',) in calls and signal.getsignal(signal.SIGTERM) is not None
