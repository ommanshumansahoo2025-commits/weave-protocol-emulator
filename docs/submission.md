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

The official page did not yet provide a final submission form when this
project was started on December 3, 2026. Creating/pushing a repository is
preparation, not a completed competition submission.

## Evidence to attach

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

Check the latest recorded status for layout, timing, DRC/LVS, precheck,
gate-level simulation, hardware measurements, and publication. Resolve every
required implementation failure before describing the entry as ready to
tape out. Complete the final organizer submission form when it becomes
available; do not substitute the optional update sign-up form for entry.
