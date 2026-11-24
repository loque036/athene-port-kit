# shared helper for fixes 119+: idempotent replace that writes only on change (keeps mtimes)
def edit(tag, path, old, new, mark=None):
    s = open(path).read()
    if (mark or new) in s:
        print("(%s): already" % tag)
    elif s.count(old) != 1:
        print("!!! PATCH FAILED: (%s) %s" % (tag, path))
    else:
        open(path, "w").write(s.replace(old, new))
        print("(%s): ok" % tag)
