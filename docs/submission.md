# Design and evidence package

I have kept the firmware, tests and implementation reports together so a
reviewer can trace the examples back to the hardware that ran them.

## Start with the firmware

The [custom challenge program](../examples/custom_challenge.wv) demonstrates
the timing instructions with a new request and response format. The
[write-up](writeup.md) explains how the program produces its response, and
the [waveform](challenge-waveform.svg) shows the result on the routed netlist.
The [host guide](host.md) describes how the program reaches instruction memory.

The same architecture runs UART TX/RX, four SPI modes, I2C writes and a JTAG
DR scan. The [examples directory](../examples) contains the assembly and
generated instruction images. The [test suite](../test/test_weave.py) loads
these programs through the chip's SPI interface and checks the pin behavior.

## Identify the layout

The official Tiny Tapeout run built the layout from commit
`8c5e4375db49aa617a42308c3c94e2146ffddd13`. Its GDS, precheck and gate-level
jobs passed. The `tt_submission` artifact includes the layout and functional
netlist. The `gatelevel_test_results` artifact includes the waveform and
test results. [Official workflow](https://github.com/ommanshumansahoo2025-commits/weave-protocol-emulator/actions/runs/47081398041)

The [ASIC report](../reports/asic.json) records the GDS and archive checksums,
PDK version, timing results and electrical warnings. The [recorded metrics](../reports/asic-metrics.csv)
give the per-corner values. Source identity checks link the current RTL
to the hardened revision. [Verification record](../reports/review-verification.json)

## Follow the other measurements

The December 7 regression exercised 820 programs across four fixed seeds.
The [verification guide](../verification/README.md) explains how to reproduce
the engine, software, protocol and FIFO checks.

The [Xen-10 measurements](../reports/xen10-board.json) record 512 physical
pin snapshots. The [FPGA guide](../fpga/README.md) provides wiring, switches
and the programming files used for that test.

The project uses Apache-2.0, with the original Tiny Tapeout template license
retained. My [AI assistance declaration](writeup.md#ai-assistance-declaration)
describes where AI contributed to development and verification.
