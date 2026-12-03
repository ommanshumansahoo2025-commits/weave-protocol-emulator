## How it works

Weave is a reprogrammable protocol emulator with two 64-word timing engines,
eight shared protocol pins with disjoint ownership, host byte queues, and a
64-record triggered trace recorder. Firmware controls data and output-enable
independently, including open-drain signaling. Every output action has a precise
clock duration. Blocking operations have optional timeouts and release pins on
fault. UART, SPI modes 0-3, and I2C controller examples live in `examples/`.

## How to test

Use the CRC-protected mode-0 SPI loader on UI0 (SCLK), UI1 (MOSI), UI2 (CS_n),
and UO0 (MISO). SCLK must be at most clk/8; leave CS high at least four clocks
between frames. `tools/weave.py` provides an assembler and host API. Reload
programs after reset or deselection. Default pin ownership: lane 0 UIO0-3,
lane 1 UIO4-7. Set UI3 high for an emergency output disable. See README.md.

## External hardware

Use 3.3 V digital interfaces on the Tiny Tapeout demo board. I2C requires
external pull-ups. Electrical bus transceivers and level shifters are external.
The separate Xen-10 FPGA project is for device 10M25SAE144C8G.
