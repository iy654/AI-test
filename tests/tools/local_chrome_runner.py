"""Run tests/test_aim.py with a locally installed Chrome instead of the Playwright-managed Chromium.

Usage:  python tests/tools/local_chrome_runner.py [all|core|modes|edge|view|internal|drone|coverage]
        CHROME_PATH=/path/to/chrome python tests/tools/local_chrome_runner.py all

Only the browser launch is patched (executable path and sandbox/SwiftShader flags); the
repository's tests run unchanged.  This is a developer convenience for fast local iteration
and is not used by the GitHub Actions workflow.
"""
import os
import runpy
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'tests'))

from playwright.sync_api._generated import BrowserType  # noqa: E402

_orig_launch = BrowserType.launch


def _launch(self, **kw):
    kw['executable_path'] = os.environ.get('CHROME_PATH', '/usr/bin/google-chrome')
    kw['args'] = list(kw.get('args') or []) + [
        '--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist',
    ]
    return _orig_launch(self, **kw)


BrowserType.launch = _launch
target = os.path.join(REPO, 'tests', 'test_aim.py')
sys.argv = [target, sys.argv[1] if len(sys.argv) > 1 else 'all']
runpy.run_path(target, run_name='__main__')
