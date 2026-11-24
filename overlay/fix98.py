# local (98): Android 16 sepolicy has allowxperm ... nlmsg rules (AVTAB_XPERMS_NLMSG = 3). libsepol writes them at
# any policy version, but the 3.10 kernel at policy version 30 only knows xperm types 1/2 and parses anything else
# as the Android M layout -> misaligned read -> "SELinux: avtab: invalid type or class" -> init
# "Could not load policy: Invalid argument" -> InitFatalReboot to bootloader (ramoops run 13, 2026-11-18).
# Fix: when writing a kernel policy at version <= 30, drop NLMSG xperm avtab entries (and count them out). Run from /src.
p = "external/selinux/libsepol/src/write.c"
s = open(p).read()
if "local (98)" in s:
    print("(98 libsepol nlmsg): already")
else:
    reps = [
        # helper before avtab_write_item
        ("static int avtab_write_item(policydb_t * p,\n",
         "/* local (98): kernels with policy version <= 30 cannot parse NLMSG xperm rules -> drop them */\n"
         "static int avtab_skip_nlmsg(const policydb_t * p, const avtab_ptr_t cur)\n"
         "{\n"
         "\treturn p->policy_type == POLICY_KERN &&\n"
         "\t       p->policyvers <= POLICYDB_VERSION_XPERMS_IOCTL &&\n"
         "\t       (cur->key.specified & AVTAB_XPERMS) && cur->datum.xperms &&\n"
         "\t       cur->datum.xperms->specified == AVTAB_XPERMS_NLMSG;\n"
         "}\n\n"
         "static int avtab_write_item(policydb_t * p,\n"),
        # skip at the top of avtab_write_item
        ("\tunsigned int i;\n\n\tif (oldvers) {\n\t\t/* Generate the old avtab format.\n",
         "\tunsigned int i;\n\n\tif (avtab_skip_nlmsg(p, cur))\t/* local (98) */\n\t\treturn POLICYDB_SUCCESS;\n\n"
         "\tif (oldvers) {\n\t\t/* Generate the old avtab format.\n"),
        # new-format nel excludes skipped entries
        ("\t\t/* New avtab format.  nel is good to go. */\n\t\tnel = cpu_to_le32(a->nel);\n",
         "\t\t/* New avtab format.  nel is good to go (minus dropped NLMSG xperms, local (98)). */\n"
         "\t\tnel = a->nel;\n"
         "\t\tfor (i = 0; i < a->nslot; i++)\n"
         "\t\t\tfor (cur = a->htable[i]; cur; cur = cur->next)\n"
         "\t\t\t\tif (avtab_skip_nlmsg(p, cur))\n"
         "\t\t\t\t\tnel--;\n"
         "\t\tnel = cpu_to_le32(nel);\n"),
        # conditional lists
        ("\t\tif (cur_list->node->parse_context)\n\t\t\tlen++;\n",
         "\t\tif (cur_list->node->parse_context && !avtab_skip_nlmsg(p, cur_list->node))\t/* local (98) */\n\t\t\tlen++;\n"),
    ]
    bad = [o for o, n in reps if s.count(o) != 1]
    for o in bad:
        print("!!! PATCH FAILED: (98) write.c anchor matches=%d: %r" % (s.count(o), o[:50]))
    if not bad:
        for o, n in reps:
            s = s.replace(o, n)
        open(p, "w").write(s)
        print("(98 libsepol nlmsg): ok")
