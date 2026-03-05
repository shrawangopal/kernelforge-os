# KernelForge OS - Makefile (Limine v10.x-binary, config placed in both common locations)

CC        := gcc
LD        := ld

CFLAGS    := -std=gnu11 -ffreestanding -fno-stack-protector -fno-pic -mno-red-zone -O2 -Wall -Wextra -mcmodel=kernel
LDFLAGS   := -nostdlib

BUILD_DIR := build
ISO_ROOT  := $(BUILD_DIR)/iso_root

KERNEL_ELF:= $(BUILD_DIR)/kernel.elf
ISO       := $(BUILD_DIR)/os.iso

LIMINE_CFG := boot/limine.cfg


LIMINE_DIR := $(BUILD_DIR)/limine
LIMINE_BRANCH := v10.x-binary
LIMINE_REPO   := https://codeberg.org/Limine/Limine.git
LIMINE_TOOL := $(LIMINE_DIR)/limine

OBJS := \
  $(BUILD_DIR)/start.o \
  $(BUILD_DIR)/kernel.o

.PHONY: all clean run iso limine

all: iso

$(BUILD_DIR):
	mkdir -p $(BUILD_DIR)

# ---- Kernel ----
$(BUILD_DIR)/start.o: kernel/start.s | $(BUILD_DIR)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD_DIR)/kernel.o: kernel/kernel.c | $(BUILD_DIR)
	$(CC) $(CFLAGS) -c $< -o $@

$(KERNEL_ELF): $(OBJS) kernel/linker.ld
	$(LD) $(LDFLAGS) -T kernel/linker.ld -o $@ $(OBJS)

# ---- Limine (binary release branch) ----
limine: $(LIMINE_TOOL)

$(LIMINE_DIR): | $(BUILD_DIR)
	@echo "[*] Cloning Limine binary release ($(LIMINE_BRANCH))..."
	@rm -rf "$(LIMINE_DIR)"
	@git clone "$(LIMINE_REPO)" "$(LIMINE_DIR)" --branch="$(LIMINE_BRANCH)" --depth=1

$(LIMINE_TOOL): $(LIMINE_DIR)
	@echo "[*] Building Limine host utility..."
	@$(MAKE) -C "$(LIMINE_DIR)"

# ---- ISO ----
iso: limine $(KERNEL_ELF)
	@echo "[*] Creating ISO root..."
	@rm -rf "$(ISO_ROOT)"
	@mkdir -p "$(ISO_ROOT)/boot"
	@cp "$(KERNEL_ELF)" "$(ISO_ROOT)/boot/kernel.elf"

	@echo "[*] Copying Limine config..."
	@test -f "$(LIMINE_CFG)" || (echo "Missing $(LIMINE_CFG)"; exit 1)
	@cp "$(LIMINE_CFG)" "$(ISO_ROOT)/boot/limine.cfg"

	@echo "[*] Copying Limine BIOS/UEFI stage files..."
	@rm -f "$(ISO_ROOT)/boot/limine"
	@mkdir -p "$(ISO_ROOT)/boot/limine"

	@test -f "$(LIMINE_DIR)/limine-bios.sys" || (echo "Missing limine-bios.sys in $(LIMINE_DIR)"; ls -la "$(LIMINE_DIR)"; exit 1)
	@test -f "$(LIMINE_DIR)/limine-bios-cd.bin" || (echo "Missing limine-bios-cd.bin in $(LIMINE_DIR)"; ls -la "$(LIMINE_DIR)"; exit 1)
	@test -f "$(LIMINE_DIR)/limine-uefi-cd.bin" || (echo "Missing limine-uefi-cd.bin in $(LIMINE_DIR)"; ls -la "$(LIMINE_DIR)"; exit 1)

	@cp "$(LIMINE_DIR)/limine-bios.sys"     "$(ISO_ROOT)/boot/limine/"
	@cp "$(LIMINE_DIR)/limine-bios-cd.bin"  "$(ISO_ROOT)/boot/limine/"
	@cp "$(LIMINE_DIR)/limine-uefi-cd.bin"  "$(ISO_ROOT)/boot/limine/"

	@echo "[*] Also copying config to /boot/limine/limine.cfg (some Limine builds look here)..."
	@cp "$(LIMINE_CFG)" "$(ISO_ROOT)/boot/limine/limine.cfg"

	@echo "[*] Copying UEFI boot executables..."
	@mkdir -p "$(ISO_ROOT)/EFI/BOOT"
	@test -f "$(LIMINE_DIR)/BOOTX64.EFI" || (echo "Missing BOOTX64.EFI in $(LIMINE_DIR)"; ls -la "$(LIMINE_DIR)"; exit 1)
	@cp "$(LIMINE_DIR)/BOOTX64.EFI" "$(ISO_ROOT)/EFI/BOOT/BOOTX64.EFI"
	@if [ -f "$(LIMINE_DIR)/BOOTIA32.EFI" ]; then cp "$(LIMINE_DIR)/BOOTIA32.EFI" "$(ISO_ROOT)/EFI/BOOT/BOOTIA32.EFI"; fi

	@echo "[*] Building bootable ISO..."
	@xorriso -as mkisofs -R -r -J \
		-b boot/limine/limine-bios-cd.bin \
		-no-emul-boot -boot-load-size 4 -boot-info-table \
		--efi-boot boot/limine/limine-uefi-cd.bin \
		-efi-boot-part --efi-boot-image --protective-msdos-label \
		"$(ISO_ROOT)" -o "$(ISO)"

	@echo "[*] Installing Limine BIOS stages into ISO (bios-install)..."
	@"$(LIMINE_TOOL)" bios-install "$(ISO)"

	@echo "[+] ISO ready: $(ISO)"

run: iso
	qemu-system-x86_64 -m 512M -cdrom "$(ISO)" -serial stdio

clean:
	rm -rf "$(BUILD_DIR)"
