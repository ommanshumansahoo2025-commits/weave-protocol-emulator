# Host interface

SPI mode 0, MSB first. UI0=SCLK, UI1=MOSI, UI2=CS_n, UO0=MISO.
SCLK must be no faster than system clock/8; leave CS high for at least four
system clocks between frames. Program loading runs from the system clock.
The board's programming JTAG interface and this firmware SPI interface are
separate connections.

Each request is exactly eight bytes: `A5 cmd addr data[31:24] data[23:16]
data[15:8] data[7:0] CRC`. CRC-8 has polynomial 0x07, initial 0, no reflection,
no final XOR, and covers the preceding seven bytes. A command commits only
after CS rises with exactly 64 bits, correct magic, and correct CRC.

Response is eight bytes: `5A status addr data[31:24] data[23:16] data[15:8]
data[7:0] CRC`. The response belongs to the **previous** frame. `Host.command`
sends the command, then a PING frame to read its response. There is no automatic
retry of side-effecting operations after uncertain communication.

| Cmd | Operation | Address/data |
|---|---|---|
| 00 | PING | returns ID 0x57560100 |
| 01 / 02 | write lane 0 / 1 program word | address 0-63, data 32 bits; stopped only |
| 03 | control | start PC in address, control bits below |
| 04 / 05 | pin ownership mask lane 0 / 1 | address zero, low data byte; both stopped |
| 06 / 07 | enqueue TX byte lane 0 / 1 | address zero, low data byte |
| 08 / 09 | dequeue RX byte lane 0 / 1 | low response byte |
| 0A | status | address 0 main, 1 FIFO counts, 2 pin masks |
| 0B | pop trace record | 32-bit record |
| 0C | trace configuration | data[7:0] change mask, [15:8] trigger mask, [23:16] trigger value |
| 0D / 0E | engine debug lane 0 / 1 | fault, running, PC, OSR, ISR |
| 10 / 11 | read lane 0 / 1 program word | address 0-63; stopped only |

Control bits: 0 start0, 1 start1, 2 stop0, 3 stop1, 4 clear engine faults and
events, 5 arm trace, 6 clear trace, 7 stop trace, 8 flush lane0 queues,
9 flush lane1 queues, 10 clear transport fault. Other bits must be zero.
Start and stop of the same lane together are invalid. Start or queue flush
requires the lane already stopped. Mask changes require both stopped and
cannot overlap ownership. Start while emergency stop/deselection is active
is rejected. Separate trace clear and arm requests are required.

Status codes: 0 OK, 1 frame/CRC error, 2 unknown command, 3 busy, 4 invalid
range/control, 5 empty, 6 full, 7 pin ownership collision. Rejected commands
have no requested side effects. Bad frame errors also set a sticky transport
fault. FIFO full/empty responses do not set that transport fault.

Main status word:

| Bits | Meaning |
|---|---|
| 31:24 | event bits |
| 23:17 | trace record count 0-64 |
| 16 | trace armed |
| 15 | trace triggered |
| 14 | trace overflow |
| 13 | transport fault |
| 12:9 | lane1 fault |
| 8:5 | lane0 fault |
| 4:2 | zero |
| 1:0 | running1, running0 |

FIFO status uses nibbles `[15:12] TX1`, `[11:8] TX0`, `[7:4] RX1`, `[3:0] RX0`.
Mask status is `[15:8] mask1`, `[7:0] mask0`.
Debug is `[31:28] fault`, `[27] running`, `[26:22] zero`, `[21:16] PC`,
`[15:8] OSR`, `[7:0] ISR`.

Example with a board-specific SPI callable:

```python
from weave import Host, assemble
from pathlib import Path
chip = Host(transfer)  # transfer(bytes) -> bytes, one continuous CS frame
assert chip.command() == 0x57560100
chip.stop()
chip.load(0, assemble(Path("examples/uart_tx.wv").read_text()))
chip.send(0, 0x55)
chip.start(1)
```

For `i2c_write.wv`, queue `len(bytes)-1`, then the address/write byte and
payload. RX returns 0 for ACK, 2 for NACK; NACK branches to STOP. For example,
`[1, 0xA0, 0x42]` sends address 0x50 and one data byte. TX can be streamed;
blocking PULL pauses with SCL low between bytes. This example's SCL period
includes synchronization latency, and is conservatively slower than 100 kHz.
