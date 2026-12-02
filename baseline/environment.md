# Test bench environment

Recorded: 01/12/2026

## Host
- Laptop OS: Windows 11
- VirtualBox: 7.2.8 r173730

## Windows VM (source)
- ISO: en-us_windows_11_consumer_editions_version_25h2_x64_dvd_9934ee4c.iso
- ISO SHA-256: A081AB202CFDA17F6924128DBD2DE8B63518AC0531BCFE3F1A1B88097C459BD4
- Edition and version: Windows 11 Education 25H2, build 26200.6584
- Activation: Azure Dev Tools for Teaching
- Local user: kofi
- VM settings: 3 CPUs, 4 GB RAM, 80 GB disk, network Adapter 1; EFI on, TPM 2.0, Secure Boot on
- Updates: Windows Update disabled (Group Policy); Edge updates disabled (EdgeUpdate policy UpdateDefault = 0); Store app updates off
- Snapshot: win-base — fresh install, Guest Additions, updates off, activated, no tool

## Linux Mint VM (target)
- ISO: linuxmint-22.3-cinnamon-64bit.iso
- ISO SHA-256: A081AB202CFDA17F6924128DBD2DE8B63518AC0531BCFE3F1A1B88097C459BD4
- Release and edition: Linux Mint 22.3, Cinnamon 6.6.4
- Kernel: 6.14.0-37-generic
- Local user: kofi
- VM settings: 2 CPUs, 4 GB RAM, 25 GB disk, network Adapter 1
- Updates: Update Manager automation off; unattended-upgrades not installed
- Snapshot: mint-base — fresh install, Guest Additions, updates off, no tool

## Bundle transfer
- Method: VirtualBox shared folder (to be set up with the tool)

## Change history
| Date | Change | Reason |
|---|---|---|
| 01/12/2026 | Initial setup | Planning phase, task p2 |
| 02/12/2026 | Repo Directory Share | Sharing directory to the repo, task p4 |
| 02/12/2026 | Winget source | winget source failed on fresh install; fixed by installing source.msix by hand; snapshot win-base-winget |