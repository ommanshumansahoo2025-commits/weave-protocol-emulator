## How it works

I designed Weave around two 64-word timing engines,
eight shared protocol pins with disjoint ownership, host byte queues, and a
64-record triggered trace recorder. Firmware controls data and output-enable
independently, including open-drain signaling. Every output action has a precise
clock duration. Blocking operations have optional timeouts and release pins on
fault. The examples cover UART TX/RX, SPI modes 0–3, I2C writes and a JTAG
scan. The custom request and response program demonstrates how uploaded
instructions define another protocol.

## How to test

Use the CRC-protected mode-0 SPI loader on UI0 (SCLK), UI1 (MOSI), UI2 (CS_n),
and UO0 (MISO). SCLK must be at most clk/8; leave CS high at least four clocks
between frames. `tools/weave.py` provides an assembler and host API. Reload
programs after reset or deselection. The default pin ownership assigns lane 0 UIO0-3,
lane 1 UIO4-7. Set UI3 high for an emergency output disable. See the [host guide](host.md) for commands and the [README](../README.md) for the measured results.

## External hardware

Use 3.3 V digital interfaces on the Tiny Tapeout demo board. I2C requires
external pull-ups. Electrical bus transceivers and level shifters are external.
The separate Xen-10 FPGA project is for device 10M25SAE144C8G.
