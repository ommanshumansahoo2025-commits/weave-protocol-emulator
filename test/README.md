# Weave pad-level tests

I use these tests to check the behavior that a host and receiver can observe.
Programs are uploaded through SPI before the test checks the protocol pins.
Eight cocotb tests exercise the host loader, UART, all four SPI modes, I2C,
trace replay, two-engine coordination, a custom protocol, and a JTAG scan.
The same Python tests run against RTL and the routed ASIC netlist. The
[verification write-up](../verification/README.md) describes their scope.

From the repository root, use Python 3.11, the packages in
`test/requirements.txt`, Icarus Verilog and Make. Run the RTL suite with
`make rtl`. The results are in `test/results.xml`.

For a local gate-level run, extract the official `tt_submission` archive
and copy `tt_submission/tt_um_weave.v` to `test/gate_level_netlist.v`.
Point `PDK_ROOT` at the installation containing `ihp-sg13cmos5l` for the
revision in the ASIC report. Run the following from the project root.
[ASIC report](../reports/asic.json)

```sh
make -C test GATES=yes
python scripts/check_results.py test/results.xml
```

Open the pad-level waveform with `gtkwave test/tb.fst` or `surfer test/tb.fst`.
The [official workflow](https://github.com/ommanshumansahoo2025-commits/weave-protocol-emulator/actions/runs/47081398041)
provides the gate-level test results and waveform in the `gatelevel_test_results` artifact.
