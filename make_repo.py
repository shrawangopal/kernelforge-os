#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent


def w(rel_path: str, content: str) -> None:
    p = ROOT / rel_path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8", newline="\n")


def ensure_dirs(*rels: str) -> None:
    for r in rels:
        (ROOT / r).mkdir(parents=True, exist_ok=True)


def main() -> None:
    ensure_dirs("kernel", "boot", "build", "scripts")

    readme = "\n".join(
        [
            "# KernelForge OS (barebones)",
            "",
            "A minimal x86_64 kernel skeleton meant for learning and expanding.",
            "",
            "## Requirements (WSL Ubuntu)",
            "- build-essential",
            "- nasm",
            "- xorriso",
            "- mtools",
            "- qemu-system-x86",
            "- git",
            "",
            "Install:",
            "  sudo apt update",
            "  sudo apt install -y build-essential nasm xorriso mtools qemu-system-x86 git",
            "",
            "## Build + Run",
            "  python3 make_repo.py",
            "  make",
            "  make run",
            "",
            "## Notes",
            "- Uses Limine as the bootloader (fetched automatically by the Makefile).",
            "- Produces an ISO in build/os.iso and boots it in QEMU.",
            "",
        ]
    )
    w("README.md", readme)

    limine_cfg = "\n".join(
        [
            "TIMEOUT=0",
            ":KernelForge OS",
            "PROTOCOL=limine",
            "KERNEL_PATH=boot:///kernel.elf",
            "",
        ]
    )
    w("boot/limine.cfg", limine_cfg)

    linker_ld = "\n".join(
        [
            "OUTPUT_FORMAT(elf64-x86-64)",
            "ENTRY(_start)",
            "",
            "SECTIONS",
            "{",
            "    . = 0xffffffff80000000;",
            "",
            "    .text : ALIGN(4096) {",
            "        *(.text .text.*)",
            "    }",
            "",
            "    .rodata : ALIGN(4096) {",
            "        *(.rodata .rodata.*)",
            "    }",
            "",
            "    .data : ALIGN(4096) {",
            "        *(.data .data.*)",
            "    }",
            "",
            "    .bss : ALIGN(4096) {",
            "        *(COMMON)",
            "        *(.bss .bss.*)",
            "    }",
            "}",
            "",
        ]
    )
    w("kernel/linker.ld", linker_ld)

    kernel_c = "\n".join(
        [
            "#include <stdint.h>",
            "#include <stddef.h>",
            "",
            "static volatile uint16_t *const VGA = (uint16_t *)0xB8000;",
            "static size_t vga_index = 0;",
            "",
            "static void vga_putc(char c) {",
            "    if (c == '\\n') {",
            "        vga_index = (vga_index / 80 + 1) * 80;",
            "        return;",
            "    }",
            "    VGA[vga_index++] = (uint16_t)c | (uint16_t)(0x0F << 8);",
            "}",
            "",
            "static void vga_print(const char *s) {",
            "    for (size_t i = 0; s[i] != 0; i++) {",
            "        vga_putc(s[i]);",
            "    }",
            "}",
            "",
            "__attribute__((noreturn))",
            "void kmain(void) {",
            "    vga_print(\"KernelForge OS booted.\\n\");",
            "    vga_print(\"If you see this, your kernel is running.\\n\");",
            "    for (;;) {",
            "        __asm__ __volatile__(\"hlt\");",
            "    }",
            "}",
            "",
        ]
    )
    w("kernel/kernel.c", kernel_c)

    start_s = "\n".join(
        [
            ".global _start",
            ".extern kmain",
            "",
            ".section .text",
            "_start:",
            "    call kmain",
            ".hang:",
            "    hlt",
            "    jmp .hang",
            "",
        ]
    )
    w("kernel/start.s", start_s)

    makefile = "\n".join(
        [
            "# KernelForge OS - Makefile",
            "",
            "ARCH      := x86_64",
            "CC        := gcc",
            "LD        := ld",
            "",
            "CFLAGS    := -std=gnu11 -ffreestanding -fno-stack-protector -fno-pic -mno-red-zone -O2 -Wall -Wextra",
            "LDFLAGS   := -nostdlib",
            "",
            "BUILD_DIR := build",
            "KERNEL_ELF:= $(BUILD_DIR)/kernel.elf",
            "ISO       := $(BUILD_DIR)/os.iso",
            "",
            "LIMINE_DIR := $(BUILD_DIR)/limine",
            "LIMINE_BIN := $(LIMINE_DIR)/limine-deploy",
            "LIMINE_CFG := boot/limine.cfg",
            "",
            "OBJS := \\",
            "  $(BUILD_DIR)/start.o \\",
            "  $(BUILD_DIR)/kernel.o",
            "",
            ".PHONY: all clean run iso limine",
            "",
            "all: iso",
            "",
            "$(BUILD_DIR):",
            "\tmkdir -p $(BUILD_DIR)",
            "",
            "limine: $(LIMINE_BIN)",
            "",
            "$(LIMINE_DIR):",
            "\tmkdir -p $(LIMINE_DIR)",
            "",
            "$(LIMINE_BIN): | $(LIMINE_DIR)",
            "\t@if [ ! -d \"$(LIMINE_DIR)/src\" ]; then \\",
            "\t\techo \"[*] Cloning Limine...\"; \\",
            "\t\tgit clone --depth=1 https://github.com/limine-bootloader/limine.git \"$(LIMINE_DIR)/src\"; \\",
            "\tfi",
            "\t@echo \"[*] Building Limine...\"",
            "\t@$(MAKE) -C \"$(LIMINE_DIR)/src\" -j",
            "\t@cp \"$(LIMINE_DIR)/src/limine-deploy\" \"$(LIMINE_BIN)\"",
            "\t@cp \"$(LIMINE_DIR)/src/limine-cd.bin\" \"$(LIMINE_DIR)/limine-cd.bin\"",
            "\t@cp \"$(LIMINE_DIR)/src/limine-eltorito-efi.bin\" \"$(LIMINE_DIR)/limine-eltorito-efi.bin\"",
            "",
            "$(BUILD_DIR)/start.o: kernel/start.s | $(BUILD_DIR)",
            "\t$(CC) $(CFLAGS) -c $< -o $@",
            "",
            "$(BUILD_DIR)/kernel.o: kernel/kernel.c | $(BUILD_DIR)",
            "\t$(CC) $(CFLAGS) -c $< -o $@",
            "",
            "$(KERNEL_ELF): $(OBJS) kernel/linker.ld",
            "\t$(LD) $(LDFLAGS) -T kernel/linker.ld -o $@ $(OBJS)",
            "",
            "iso: limine $(KERNEL_ELF)",
            "\t@echo \"[*] Creating ISO...\"",
            "\t@rm -rf $(BUILD_DIR)/iso_root",
            "\t@mkdir -p $(BUILD_DIR)/iso_root/boot",
            "\t@cp $(KERNEL_ELF) $(BUILD_DIR)/iso_root/boot/kernel.elf",
            "\t@cp $(LIMINE_CFG) $(BUILD_DIR)/iso_root/boot/limine.cfg",
            "\t@cp $(LIMINE_DIR)/limine-cd.bin $(BUILD_DIR)/iso_root/boot/",
            "\t@cp $(LIMINE_DIR)/limine-eltorito-efi.bin $(BUILD_DIR)/iso_root/boot/",
            "",
            "\t@xorriso -as mkisofs \\",
            "\t\t-b boot/limine-cd.bin \\",
            "\t\t-no-emul-boot -boot-load-size 4 -boot-info-table \\",
            "\t\t--efi-boot boot/limine-eltorito-efi.bin \\",
            "\t\t-efi-boot-part --efi-boot-image --protective-msdos-label \\",
            "\t\t$(BUILD_DIR)/iso_root -o $(ISO)",
            "",
            "\t@$(LIMINE_BIN) $(ISO)",
            "\t@echo \"[+] ISO ready: $(ISO)\"",
            "",
            "run: iso",
            "\tqemu-system-x86_64 -m 512M -cdrom $(ISO)",
            "",
            "clean:",
            "\trm -rf $(BUILD_DIR)",
            "",
        ]
    )
    w("Makefile", makefile)

    print("[+] Wrote project files successfully.")
    print("Next (in WSL):")
    print("  python3 make_repo.py")
    print("  make")
    print("  make run")


if __name__ == "__main__":
    main()
