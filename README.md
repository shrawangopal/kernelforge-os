# KernelForge OS (WIP)

A minimal x86_64 kernel skeleton I built to learn low-level systems, toolchains, and boot pipelines.  
Right now it’s a learning repo and not a complete OS.

## What it currently does
- Freestanding x86_64 kernel entry
- Simple VGA text output
- Builds an ELF kernel
- Boot pipeline is in progress (Limine/QEMU workflow may vary by environment)

## Why this repo exists
I wanted hands-on experience with:
- freestanding C/asm builds
- linker scripts and memory layout
- bootloaders and ISO creation
- QEMU-based testing

## Build notes
This project was developed in WSL Ubuntu. Tooling and bootloader steps are still being stabilized, so consider this repo a work in progress.

## Roadmap (planned)
- Reliable Limine boot ISO pipeline
- Serial logging
- Interrupts (IDT) and basic drivers
- Memory allocator
- Simple shell / input

## License
MIT (or choose your preferred license)
