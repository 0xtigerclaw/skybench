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
print(', '.join(sorted(apps - ALLOWED)))
