# Competition requirement audit

Source: Jane Street competition announcement and FAQ, checked December 4, 2026.
https://blog.janestreet.com/protocol-emulator-asic-competition/

This audit distinguishes implementation from completed submission evidence.
`reports/status.json` records the latest actual runs.

| Rule or FAQ item | Project evidence | Status |
|---|---|---|
| Open-source, general-purpose protocol emulator | Shared programmable ISA, writable stores, host API, Apache-2.0 | Implemented |
| New protocols after fabrication | The same netlist executes firmware for a custom challenge and captured waveform replay | RTL and gate-level tests passed |
| Start with UART, SPI, I2C | UART TX/RX, SPI modes 0-3, I2C write/ACK/stretch examples and black-box tests | RTL and gate-level tests passed |
| Optional additional protocols | JTAG DR scan with TAP-sequence test, custom data and pulse protocols | RTL and gate-level tests passed |
| Optional USB/Ethernet stretch goals | No verified implementations claimed | Not included; optional |
| CPU not required; reprogrammable design required | Two engines with same generic instruction set | Implemented |
| Use Tiny Tapeout IHP template, main/CMOS5L | Official template base; source/config and `ttihp27a` workflow | Configured |
| IHP 130 nm CMOS5L | IHP PDK and GDS hash in `reports/asic.json` | Official hardening passed |
| Maximum 8x4 tiles | Final die 1724.16 × 710.64 µm | Boundary precheck passed |
| Make useful use of area | Two 64x32 stores, byte FIFOs, 64x32 trace store, two engines | 73.91% standard-cell utilization |
| 24 digital TT pins plus clock/reset | Exact standard module; eight protocol bidirectional pins, host/status pins | Interface checked |
| 8x4 tile has 1.2 V supply | Standard cells using template power pins and supply configuration | Official precheck passed |
| Run synthesis and P&R and close selected clock | At 50 MHz, worst setup +2.633 ns, worst hold +0.126 ns across three reported corners | Passed post-route setup and hold |
| Document loading method | Mode-0 CRC SPI; readback; `docs/host.md` | Implemented/tested |
| Include assembler/toolchain and examples | `tools/weave.py`, `.wv` sources and reproducible `.hex` images | Implemented/tested |
| Proper ASIC reset; reload after deselection | State reset, valid-bit reset, safe enables, reload documented | RTL tested |
| External pullups/transceivers documented | I2C external pullups and 3.3 V digital interface notes | Documented |
| SRAM power/grid checks if using macros | No SRAM macro in current design | Not applicable |
| Custom SDC must replace all constraints if used | Uses template ASIC clock/I/O constraints; separate FPGA SDC | No custom ASIC SDC |
| No fixed protocol speed requirements | UART ~115200, SPI 500 kHz, conservative standard-mode I2C | RTL measurements documented |
| Concurrent protocols/controller+target roles are pluses | Concurrent SPI/UART FPGA wrapper simulated; UART TX/RX, SPI/I2C controller | Partial optional coverage |
| Public repository with RTL/tests | Source, examples, tests and reports are in the linked repository | Make public before submission |
| Passing GDS through Tiny Tapeout flow | Routed GDS, zero final routing DRC and LVS errors | Passed |
| Passing Tiny Tapeout precheck | Official KLayout CMOS5L DRC and nine other checks | 10/10 passed |
| Gate-level simulation strongly recommended | Pad-level protocol suite on the official netlist | 8/8 passed |
| Architecture and instruction-set documentation | `docs/architecture.md`, `docs/isa.md`, `docs/host.md` | Written |
| Verification methodology write-up | `verification/README.md`, `docs/writeup.md`, recorded results | Written |
| AI tools allowed; describe their use | Brief factual AI disclosure in write-up | Included |
| Teams optional; one entry per team | One project in the user's repository | Prepared; team/contact details user-owned |
| Deadline January 18, 2027 23:59 AoE | `docs/submission.md`; IST conversion included | Final submission still needed |
| Final submission via organizer form | Announcement had no final form on audit date | Await organizer form |
| Video/demo optional | Xen-10 configured over USB. 512 JTAG samples checked startup and protocol pin activity | Physical smoke test passed. Payload and timing capture remains open |

The [official GDS, precheck and gate-level run](https://github.com/ommanshumansahoo2025-commits/weave-protocol-emulator/actions/runs/47081398041)
identifies the hardened source revision. The [ASIC metrics](../reports/asic.json)
also record the flow's electrical-limit warnings.
