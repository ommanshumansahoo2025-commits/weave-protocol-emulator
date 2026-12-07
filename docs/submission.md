# Submission record

Official competition: https://blog.janestreet.com/protocol-emulator-asic-competition/

Deadline: January 18, 2027, 23:59 Anywhere on Earth, which is January 19,
2027, 17:29 India Standard Time. Recheck the official page before submitting.

## Required material

- Public repository containing RTL, tests, architecture/ISA documentation,
  assembler/host tooling, example firmware, and verification write-up.
- Passing Tiny Tapeout CMOS5L 8x4 GDS build and precheck.
- Gate-level simulation evidence is strongly recommended by the organizers.
- Describe AI use accurately. A video is optional and would strengthen the
  flexibility demonstration if it shows firmware changing on the same device.

As of December 4, 2026, the organizers say the final submission form will
appear closer to the deadline. Submission remains open as an action for the
entrant once that form is available.

## Confirmed submission package

The [repository](https://github.com/ommanshumansahoo2025-commits/weave-protocol-emulator)
contains the sources, assembler, examples and verification write-up. Make
the repository public before submitting its URL. The
[official workflow](https://github.com/ommanshumansahoo2025-commits/weave-protocol-emulator/actions/runs/47081398041)
produced the `tt_submission` layout archive from `8c5e4375db49aa617a42308c3c94e2146ffddd13`.
Its three jobs passed. The [ASIC report](../reports/asic.json) records
archive and GDS checksums, 10 prechecks, 8 gate-level tests, timing
and electrical warnings. Subsequent changes to the verification harness
and documentation preserve the hardened Verilog.

## Optional demonstration material

`reports/status.json` records actual tool results and source hashes.
Keep the full build/precheck artifacts from GitHub Actions. Add physical
Xen-10 captures with clock rate, pin wiring, program image/hash, expected
decoded data, measured output intervals, and the unchanged FPGA bitstream.

A short demonstration sequence:

1. Show the unchanged RTL/bitstream hash and load UART/SPI firmware.
2. Load I2C/JTAG firmware without changing the FPGA configuration.
3. Load the custom challenge protocol and show the computed response.
4. Capture a waveform, compile it to firmware, and replay it.
5. Change one recorded value for deliberate fault injection, then show
   the changed waveform and the same hardware image.

## Final gates

Enter the public repository URL in the organizer's final submission form
once it opens. Keep the workflow link and layout archive with the entry.
