# Competition requirement audit

Source: Jane Street competition announcement and FAQ, checked December 3, 2026.
https://blog.janestreet.com/protocol-emulator-asic-competition/

This audit distinguishes implementation from completed submission evidence.
`reports/status.json` records the latest actual runs.

| Rule or FAQ item | Project evidence | Status |
|---|---|---|
| Open-source, general-purpose protocol emulator | Shared programmable ISA, writable stores, host API, Apache-2.0 | Implemented |
| New protocols after fabrication | All protocol behavior in uploaded programs; custom challenge and trace/replay tests | RTL demonstrated |
| Start with UART, SPI, I2C | UART TX/RX, SPI modes 0-3, I2C write/ACK/stretch examples and black-box tests | RTL demonstrated |
| Optional additional protocols | JTAG DR scan with TAP-sequence test; custom data and pulse protocols | RTL demonstrated |
| Optional USB/Ethernet stretch goals | No verified implementations claimed | Not included; optional |
| CPU not required; reprogrammable design required | Two engines with same generic instruction set | Implemented |
| Use Tiny Tapeout IHP template, main/CMOS5L | Official template base; source/config and `ttihp27a` workflow | Configured |
| IHP 130 nm CMOS5L | GDS action `pdk: ihp-sg13cmos5l`, pinned tools/PDK | Physical run pending |
| Maximum 8x4 tiles | `info.yaml` tiles 8x4; generated die 1724.16 x 710.64 um | Configured; fit pending |
| Make useful use of area | Two 64x32 stores, byte FIFOs, 64x32 trace store, two engines | Physical area/routing pending |
| 24 digital TT pins plus clock/reset | Exact standard module; eight protocol bidirectional pins, host/status pins | Interface checked |
| 8x4 tile has 1.2 V supply | Pure standard-cell design; 3.3 V board I/O through TT wrapper | Configured; precheck pending |
| Run synthesis and P&R; close selected clock | Generic synthesis done; 50 MHz ASIC target | Mapped CMOS5L/P&R timing pending |
| Document loading method | Mode-0 CRC SPI; readback; `docs/host.md` | Implemented/tested |
| Include assembler/toolchain and examples | `tools/weave.py`, `.wv` sources and reproducible `.hex` images | Implemented/tested |
| Proper ASIC reset; reload after deselection | State reset, valid-bit reset, safe enables, reload documented | RTL tested |
| External pullups/transceivers documented | I2C external pullups and 3.3 V digital interface notes | Documented |
| SRAM power/grid checks if using macros | No SRAM macro in current design | Not applicable |
| Custom SDC must replace all constraints if used | Uses template ASIC clock/I/O constraints; separate FPGA SDC | No custom ASIC SDC |
| No fixed protocol speed requirements | UART ~115200, SPI 500 kHz, conservative standard-mode I2C | RTL measurements documented |
| Concurrent protocols/controller+target roles are pluses | Concurrent SPI/UART FPGA wrapper simulated; UART TX/RX, SPI/I2C controller | Partial optional coverage |
| Public repository with RTL/tests | Public source, examples, tests and reports in the linked repository | Published |
| Passing GDS through Tiny Tapeout flow | Official workflow supplied | Required gate pending |
| Passing Tiny Tapeout precheck | Official precheck job supplied | Required gate pending |
| Gate-level simulation strongly recommended | Pad-level suite supports `GATES=yes` | Pending netlist |
| Architecture and instruction-set documentation | `docs/architecture.md`, `docs/isa.md`, `docs/host.md` | Written |
| Verification methodology write-up | `verification/README.md`, `docs/writeup.md`, recorded results | Written |
| AI tools allowed; describe their use | Brief factual AI disclosure in write-up | Included |
| Teams optional; one entry per team | One project in the user's repository | Prepared; team/contact details user-owned |
| Deadline January 18, 2027 23:59 AoE | `docs/submission.md`; IST conversion included | Final submission still needed |
| Final submission via organizer form | Announcement had no final form on audit date | Await organizer form |
| Video/demo optional | Xen-10 configured over USB. 512 JTAG samples checked startup and protocol pin activity | Physical smoke test passed. Payload and timing capture remains open |

A successful FPGA compile is not evidence of ASIC DRC/LVS, pad timing,
physical board operation, or competition submission. Update the pending rows
only after the corresponding result is observed.
