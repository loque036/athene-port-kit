# local (122): /dev/ion back into zygote's fd allowlist. Run from /src.
from fixlib24 import edit
edit("122", "frameworks/base/core/jni/fd_utils.cpp",
     '        "/dev/urandom",\n',
     '        "/dev/urandom",\n        "/dev/ion", // local (122): 3.10 ion heap\n')
