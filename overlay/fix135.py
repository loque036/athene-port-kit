# local (135): netlink address messages without IFA_FLAGS (kernel < 3.14).
# RtNetlinkAddressMessage.parse() returns null when IFA_FLAGS is missing; the 3.10 kernel never
# sends it. IpClient logs "unparsable netlink msg" for every RTM_NEWADDR/DELADDR, never sees the
# DHCP address it just configured, provisioning never completes ("Obtaining IP address..."), the
# address is torn down again and the network has no route. Wi-Fi associates but stays offline.
# Fix: IFA_FLAGS is optional; keep the 8 flag bits from ifaddrmsg (the pre-3.14 behaviour).
# Run from /src.
import sys; sys.path.insert(0, "/jobs/overlay")
from fixlib24 import edit

edit("135", "packages/modules/Connectivity/staticlibs/device/com/android/net/module/util/netlink/RtNetlinkAddressMessage.java",
     "        nlAttr = StructNlAttr.findNextAttrOfType(IFA_FLAGS, byteBuffer);\n"
     "        if (nlAttr == null) return null;\n"
     "        final Integer value = nlAttr.getValueAsInteger();\n"
     "        if (value == null) return null;\n"
     "        addrMsg.mFlags = value;\n",
     "        nlAttr = StructNlAttr.findNextAttrOfType(IFA_FLAGS, byteBuffer);\n"
     "        // local (135): kernels before 3.14 have no IFA_FLAGS; keep the ifaddrmsg flags\n"
     "        if (nlAttr != null) {\n"
     "            final Integer value = nlAttr.getValueAsInteger();\n"
     "            if (value == null) return null;\n"
     "            addrMsg.mFlags = value;\n"
     "        }\n",
     mark="local (135)")
