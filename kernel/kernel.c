#include <stdint.h>
#include <stddef.h>

static volatile uint16_t *const VGA = (uint16_t *)0xB8000;
static size_t vga_index = 0;

static void vga_putc(char c) {
    if (c == '\n') {
        vga_index = (vga_index / 80 + 1) * 80;
        return;
    }
    VGA[vga_index++] = (uint16_t)c | (uint16_t)(0x0F << 8);
}

static void vga_print(const char *s) {
    for (size_t i = 0; s[i] != 0; i++) {
        vga_putc(s[i]);
    }
}

__attribute__((noreturn))
void kmain(void) {
    vga_print("KernelForge OS booted.\n");
    vga_print("If you see this, your kernel is running.\n");
    for (;;) {
        __asm__ __volatile__("hlt");
    }
}
