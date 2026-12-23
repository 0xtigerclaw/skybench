"""List other apps with a window on screen, so an agent cannot see or click them. Names only, no titles or pictures."""
import Quartz

ALLOWED = {'Safari', 'Claude', 'Terminal'}
found = Quartz.CGWindowListCopyWindowInfo(
    Quartz.kCGWindowListOptionOnScreenOnly | Quartz.kCGWindowListExcludeDesktopElements, Quartz.kCGNullWindowID)
apps = set()
for w in found:
    size = w['kCGWindowBounds']
    if w['kCGWindowLayer'] == 0 and w.get('kCGWindowAlpha', 1) and size['Width'] > 60 and size['Height'] > 60:
        apps.add(w['kCGWindowOwnerName'])
# Look at every Safari window, also hidden ones: a page can open inside a full-screen window that is out of sight.
every = Quartz.CGWindowListCopyWindowInfo(Quartz.kCGWindowListOptionAll, Quartz.kCGNullWindowID)
screens = {Quartz.CGDisplayBounds(d).size.width for d in Quartz.CGGetActiveDisplayList(16, None, None)[1]}
if any(w.get('kCGWindowOwnerName') == 'Safari' and w['kCGWindowLayer'] == 0
       and w['kCGWindowBounds']['Height'] > 200   # not a menu bar
       and w['kCGWindowBounds']['Width'] in screens for w in every):
    apps.add('Safari (full width, make it normal size)')
print(', '.join(sorted(apps - ALLOWED)))
