# Weave: program the pins, measure the result

Weave is an open-source protocol-emulator ASIC entry for the Jane Street
competition. Two programmable engines share eight digital pins. Firmware
defines pin values, output enables, sampling, branches, byte queues, waits,
timeouts, arithmetic, and inter-engine events. A triggered recorder captures
pin transitions; the host compiles them back into cycle-timed firmware,
optionally changing data to inject a fault.

**The 8x4 CMOS5L layout passed all 10 Tiny Tapeout prechecks and all 8
gate-level tests.** At 50 MHz, the worst post-route setup slack was +2.633 ns
and the worst hold slack was +0.126 ns. A Xen-10 FPGA also ran SPI and UART
concurrently. See the [official build](https://github.com/ommanshumansahoo2025-commits/weave-protocol-emulator/actions/runs/47081398041)
and [measured results](reports/status.json).

## What demonstrates flexibility?

The same RTL runs UART TX/RX, SPI modes 0-3, an I2C controller with open-drain
signaling and clock stretching, a JTAG DR scan, and an intentionally new
request/response data protocol. The custom protocol samples input data, XORs
it, moves the result to a shift register, and transmits seven-clock symbols
with a thirteen-clock trailer. All that behavior comes from uploaded
instructions in `examples/custom_challenge.wv`.

![Gate-level trace showing the custom response, eight seven-clock symbols and a thirteen-clock trailer](docs/challenge-waveform.svg)

In the official gate-level run, the host uploaded the program, asserted the
request and received `0xA9` for masked input `0x0C`. The final low interval
lasted 260 ns. See the [assembly](examples/custom_challenge.wv),
[test](test/test_weave.py) and [trace timestamps](reports/challenge-trace.json).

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
On a physical Xen-10, 512 JTAG samples showed both engines running and the
fault signal low throughout. The samples captured both levels on SPI clock,
chip select, MOSI and UART TX. Payloads and bit times were tested in simulation.
See the [measured pin counts](reports/xen10-board.json) and
[board setup](fpga/README.md).

## ASIC build and submission

The project starts from the official Tiny Tapeout IHP template. The GDS and
precheck workflow targets `ihp-sg13cmos5l` with `tt-gds-action@ttihp27a`, followed
by gate-level simulation. Consult the
[current ASIC runs](https://github.com/ommanshumansahoo2025-commits/weave-protocol-emulator/actions/workflows/gds.yaml)
for build and precheck results.

See [docs/requirements.md](docs/requirements.md) for the requirement audit,
[docs/submission.md](docs/submission.md) for remaining gates, and
[docs/writeup.md](docs/writeup.md) for the technical narrative and development
disclosure.
License: Apache-2.0; the Tiny Tapeout template's license is retained.
