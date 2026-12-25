"""Checks the Linux desktop with no AI: fills the practice form through TuriX's own mouse and keyboard code."""
import asyncio, os, subprocess, sys, time
sys.path.insert(0, '/turix'); os.chdir('/bench')
os.environ['BROWSER'] = '/bench/cloud/browser.sh %s &'
from src.linux.actions import LinuxActions
hands, n = LinuxActions(), 0
async def shot(name):
    await asyncio.sleep(1); await hands.take_screenshot(f'/out/{name}.png')
async def main():
    log = open('/out/terminal.log', 'w')
    p = subprocess.Popen([sys.executable, 'skybench.py', 'run', '--agent', 'hands', '--agent-version', '0', '--model', 'none',
                          '--challenge', 'job-application', '--seed', '1', '--helped', '0', '--limit', '25', '--out', '/out',
                          '--cmd', 'sleep 100'], stdout=log, stderr=log)
    await asyncio.sleep(7); await shot('1-cv')
    print('screen', hands.getscreen_size(), flush=True)
    await hands.scroll(500, 600, -20); await shot('2-cv-scrolled')
    await hands.scroll(500, 600, 20); await shot('3-cv-back')
    p.wait()
asyncio.run(main())
