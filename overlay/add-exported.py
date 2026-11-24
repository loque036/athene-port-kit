#!/usr/bin/env python3
# Android 12+: components with an <intent-filter> must declare android:exported.
# Adds android:exported="true" (the pre-12 implicit default) to every activity/service/receiver/
# activity-alias that has an intent-filter and no exported attribute. Idempotent.
import re, sys

def fix(text):
    out, pos, n = [], 0, 0
    for m in re.finditer(r'<(activity-alias|activity|service|receiver)\b([^>]*)>', text):
        tag, attrs = m.group(1), m.group(2)
        if attrs.rstrip().endswith('/'):
            continue  # self-closing: no intent-filter
        end = text.find('</%s>' % tag, m.end())
        body = text[m.end():end] if end != -1 else ''
        if '<intent-filter' in body and 'android:exported' not in attrs:
            out.append(text[pos:m.start()])
            out.append('<%s android:exported="true"%s>' % (tag, attrs))
            pos = m.end()
            n += 1
    out.append(text[pos:])
    return ''.join(out), n

for p in sys.argv[1:]:
    s = open(p).read()
    s2, n = fix(s)
    if n:
        open(p, 'w').write(s2)
    print('%s: %d added' % (p, n))
