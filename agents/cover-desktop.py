"""Covers the desktop's files with a plain grey sheet, behind every app window, until the process PID ends.
Changes no setting. Usage: cover-desktop.py PID"""
import os, sys
import AppKit, Quartz
from Foundation import NSTimer
pid = int(sys.argv[1])
app = AppKit.NSApplication.sharedApplication()
app.setActivationPolicy_(AppKit.NSApplicationActivationPolicyAccessory)   # no Dock icon, never takes the front
sheets = []
for screen in AppKit.NSScreen.screens():
    w = AppKit.NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(screen.frame(), 0, 2, False)
    w.setLevel_(Quartz.CGWindowLevelForKey(Quartz.kCGDesktopIconWindowLevelKey) + 1)
    w.setBackgroundColor_(AppKit.NSColor.grayColor())
    w.setCollectionBehavior_(AppKit.NSWindowCollectionBehaviorCanJoinAllSpaces | AppKit.NSWindowCollectionBehaviorStationary)
    w.orderBack_(None); sheets.append(w)
def check(timer):
    try: os.kill(pid, 0)
    except OSError: app.terminate_(None)
NSTimer.scheduledTimerWithTimeInterval_repeats_block_(0.5, True, check)
app.run()
