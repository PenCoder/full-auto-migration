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
- Application versions in the Mint repositories (`apt policy firefox thunderbird`, recorded 02/12/2026):
  | Package | Installed (snapshot mint-base) | Candidate (packages.linuxmint.com) |
  |---|---|---|
  | firefox | 146.0.1+linuxmint1+zena | 161.0+linuxmint1 |
  | thunderbird | 1:140.6.0esr+linuxmint1+zena | 1:153.8.0esr+linuxmint1 |
  The Ubuntu entries (`1:1snap1-0ubuntu5`, `2:1snap1-0ubuntu3`) are snap stubs from archive.ubuntu.com with a lower priority (500) than the Mint repository (700).
- Application versions after `apt upgrade` (`apt policy firefox thunderbird`, recorded 02/12/2026):
  | Package | Installed = Candidate |
  |---|---|
  | firefox | 161.0+linuxmint1 |
  | thunderbird | 1:153.8.0esr+linuxmint1 |
- Planned (task p5d): Mint is updated once with `apt upgrade` before G1 (snapshot mint-updated), and the resulting versions are recorded here. Once the reference set is frozen, the package cache for all expected Linux equivalents is filled. Only the tool installation and the final snapshot mint-clean happen in week 11. The table above stays as the state of 02/12/2026.

## Bundle transfer
- Method: VirtualBox shared folder (to be set up with the tool)

## Change history
| Date | Change | Reason |
|---|---|---|
| 01/12/2026 | Initial setup | Planning phase, task p2 |
| 02/12/2026 | Repo Directory Share | Sharing directory to the repo, task p4 |
| 02/12/2026 | Winget source | winget source failed on fresh install; fixed by installing source.msix by hand; snapshot win-base-winget |
| 02/12/2026 | Application versions | Recorded apt policy for Firefox and Thunderbird on the Mint VM, for the reason code version_mismatch in app_set.yaml (task p6) |
| 02/12/2026 | Mint updated | apt upgrade done; Firefox 161.0 and Thunderbird 153.8.0 ESR recorded (task p5d) |