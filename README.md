# Weave: program the pins, measure the result

Weave is an open-source protocol-emulator ASIC entry for the Jane Street
competition. Two programmable engines share eight digital pins. Firmware
defines pin values, output enables, sampling, branches, byte queues, waits,
timeouts, arithmetic, and inter-engine events. A triggered recorder captures
pin transitions; the host compiles them back into cycle-timed firmware,
optionally changing data to inject a fault.

**Current evidence is recorded in [reports/status.json](reports/status.json).**
The evidence distinguishes RTL simulation, FPGA compilation, physical
verification, and tests that still require hardware.

## What demonstrates flexibility?

The same RTL runs UART TX/RX, SPI modes 0-3, an I2C controller with open-drain
signaling and clock stretching, a JTAG DR scan, and an intentionally new
request/response data protocol. The custom protocol samples input data, XORs
it, moves the result to a shift register, and transmits seven-clock symbols
with a thirteen-clock trailer. All that behavior comes from uploaded
instructions in `examples/custom_challenge.wv`.

The trace-to-replay test captures a waveform, compiles a new program, reloads
the chip over its serial host interface, and checks transition intervals.
New programs require no RTL or FPGA bitstream change. See
[docs/architecture.md](docs/architecture.md), [docs/isa.md](docs/isa.md),
and [docs/host.md](docs/host.md).

| Resource | Implementation |
|---|---|
| Engines | 2 independent sequencers, one instruction action per clock |
| Program store | 64 x 32 bits per engine, writable while stopped |
| Registers | 8-bit X, Y, output shift register, input shift register |
| Pins | 8 bidirectional, disjoint configurable engine ownership |
| Byte queues | Separate 8-byte TX and RX FIFOs for each engine |
| Timing | 1-4096-clock action dwell; optional 1-4095-clock blocking timeout |
| Coordination | 8 shared event bits; atomic simultaneous engine start |
| Capture | 64 transition records, trigger, 16-bit interval, overflow flag |
| ASIC target | IHP SG13CMOS5L, Tiny Tapeout 8x4, 50 MHz timing target |
| FPGA | Xen-10, MAX 10 10M25SAE144C8G, 50 MHz |

## Run the verification

Use Linux or WSL with Python 3.11, Icarus, Verilator, Yosys, Z3, and Make.

```sh
python3.11 -m venv .venv
. .venv/bin/activate
pip install -r test/requirements.txt
make verify
```

Tests use pad-level interactions without internal-force shortcuts. `make rtl`
is also the suite used by the template's gate-level simulation. `make engine`
compares the engine against a separate Python specification; `make formal`
checks FIFO occupancy/order over a bounded time window and covers replacement
of a full queue. Formal checks guard against missing properties.
[verification/README.md](verification/README.md) describes scope and limitations.

## Assemble and run firmware

```sh
python tools/weave.py examples/uart_tx.wv -o uart.hex
python scripts/generate_examples.py
```

`tools/weave.py` supplies an assembler and a transport-independent host library.
Give `Host` an SPI transfer callable that keeps CS low for a complete eight-byte
frame and leaves it high between frames. The loader checks CRC-8 and length;
the library verifies program readback. Stop, reset, timeout, invalid fetch,
failed assertion, and emergency input release the affected output enables.

## Try it on the college Xen-10

Open `fpga/xen10.qpf` in Quartus. Pin assignments are included. Autonomous mode
loads both engines through the ASIC SPI loader, then runs SPI on UIO0-3 and
UART TX on UIO4. After FPGA configuration, this demo needs no external host.
See [fpga/README.md](fpga/README.md) for switches, connector pins, programming,
and external SPI mode for loading new firmware. Compilation does not establish
that a physical board has been tested.

## ASIC build and submission

The project starts from the official Tiny Tapeout IHP template. The GDS and
precheck workflow targets `ihp-sg13cmos5l` with `tt-gds-action@ttihp27a`, followed
by gate-level simulation. Run it on a public repository before submission.
The public repository is maintained under the project author's GitHub account.

See [docs/requirements.md](docs/requirements.md) for the requirement audit,
[docs/submission.md](docs/submission.md) for remaining gates, and
[docs/writeup.md](docs/writeup.md) for the technical narrative and development
disclosure.
License: Apache-2.0; the Tiny Tapeout template's license is retained.
