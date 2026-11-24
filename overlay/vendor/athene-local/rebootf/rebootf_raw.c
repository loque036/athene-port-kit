/* freestanding arm64: sync(); reboot(MAGIC1, MAGIC2, RESTART2, argv[1] or "bootloader") */
static long sc4(long n, long a, long b, long c, long d) {
    register long x8 __asm__("x8") = n; register long x0 __asm__("x0") = a;
    register long x1 __asm__("x1") = b; register long x2 __asm__("x2") = c;
    register long x3 __asm__("x3") = d;
    __asm__ volatile("svc #0" : "+r"(x0) : "r"(x8), "r"(x1), "r"(x2), "r"(x3) : "memory");
    return x0;
}
void start_c(long* sp) {
    long argc = sp[0]; char** argv = (char**)(sp + 1);
    const char* t = argc > 1 ? argv[1] : "bootloader";
    sc4(81, 0, 0, 0, 0);                                   /* sync */
    sc4(142, 0xfee1dead, 672274793, 0xA1B2C3D4, (long)t); /* reboot RESTART2 */
    sc4(93, 1, 0, 0, 0);                                   /* exit(1) if it returns */
}
__asm__(".global _start\n_start:\n mov x0, sp\n bl start_c\n");
