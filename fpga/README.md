# Xen-10 prototype

I used the college Xen-10 to exercise the same core as the ASIC. An FPGA
wrapper feeds serial commands to the host loader, loads SPI and UART
firmware, and starts both engines. The [board record](../reports/xen10-board.json)
contains the measured pin levels from that run.

Target: Altera MAX 10 **10M25SAE144C8G**, Xen-10 board. Pin mappings are from
the supplied Xen10 User Manual, August 21, 2024, Tables 1, 2, 3, and 6.
The supplied manual is not bundled in this source repository.

[Download the Xen-10 programming files](prebuilt/weave-xen10.zip) for the
10M25SAE144C8G. The ZIP contains the Quartus SOF and the SVF used for the
USB board test. For the onboard FT2232, extract the SVF and follow the
USB-only hardware check below.

## Build

Open `xen10.qpf` with Quartus Prime Lite including MAX 10 support, then run
Processing > Start Compilation. From a Quartus shell:

```sh
quartus_sh --flow compile xen10
```

The programming file is `build/xen10.sof`. Use the board's normal JTAG
programming procedure. The manual also describes creating an SVF in Quartus
and loading it with the supplied MAX 10 UrJTAG distribution. Existing FT2232
drivers/programmer configuration are board-specific; no driver changes are
part of this project.

## Autonomous mode

Set all switches OFF. SW8 is active-high reset; turn it ON and then OFF to
restart. On power-on the FPGA wrapper also holds reset briefly.

The wrapper feeds CRC-protected serial frames into the unchanged ASIC loader,
loads SPI firmware in lane0 and UART TX firmware in lane1, and starts both.
SPI repeatedly sends 0xA5 at 500 kHz. UART on PROTO4 repeatedly sends 0x55
at approximately 115200 baud. The loader drains SPI receive data each loop
to avoid filling the receive queue. `verify_fpga.py` simulates this entire
path and checks repeated data, both running engines, and emergency release.

Probe HEADER-1 pins 1 (SCLK), 2 (MOSI), 4 (CS_n), and 5 (UART TX). Pin 3 is
SPI MISO. It may be tied to MOSI for a physical loopback test. Use header
pin 31 as ground. Digital I/O is 3.3 V; header pin 32 is the board 3.3 V
supply, not a signal. PB1 is the emergency stop.

| Board LED | Meaning |
|---|---|
| LED1 | reset released |
| LED2 | IRQ/data available |
| LED3 | lane0 running |
| LED4 | lane1 running |
| LED5 | trace full |
| LED6 | fault |
| LED7 | external SPI mode |
| LED8 | autonomous initial load completed |

## Upload new protocols without an FPGA rebuild

Hold SW8 ON, turn SW1 ON, then turn SW8 OFF. The autonomous loader is
disconnected. Connect an external 3.3 V mode-0 SPI host to HEADER-1:

| Header pin | FPGA pin | Function |
|---|---|---|
| 9 | 86 | host SCLK |
| 10 | 87 | host MOSI |
| 11 | 88 | host CS_n |
| 12 | 89 | host MISO |
| 31 | GND | common ground |

PROTO0-7 are HEADER-1 pins 1-8, FPGA pins 75,76,77,78,79,81,84,85.
The 50 MHz oscillator is FPGA pin 26. These pins are explicitly assigned
in `xen10.qsf`; the project reserves unused pins as inputs with tri-state.
The USB FT2232 JTAG connection is not assumed to expose a firmware UART or
SPI bridge. Use the host API with an actual SPI transport on these pins.

In external-host mode, each new program is uploaded to the core's instruction
store through SPI. That is the path used to change protocol behavior after
the FPGA has been configured. The [host guide](../docs/host.md) documents
the commands, readback and byte queues.

## Repeat the USB-only hardware check

With all switches off, run the board-supplied UrJTAG console. Enter
`cable ft2232` and `detect`. Check for one Altera 10M25SAE144 in the chain.
Load the volatile image with `svf weave-xen10.svf stop` from a directory
where the SVF is available, then quit. The board's UrJTAG clips input
lines at 100 characters, so keep the SVF path short.

From the repository root on Windows, run the following with the path to the
board-supplied UrJTAG executable.

```powershell
python scripts/check_xen10.py C:\path\to\UrJTAG\jtag.exe
```

The script takes 512 boundary-scan snapshots of the running circuit.
It checks both engines, reset, fault, loader completion and protocol pin
activity. The [bench result](../reports/xen10-board.json) gives the count
of high and low samples for each pin. SPI and UART payloads and edge timing
require a sufficiently fast, time-referenced capture.
