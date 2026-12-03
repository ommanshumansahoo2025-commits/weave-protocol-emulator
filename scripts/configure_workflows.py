from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
WF=ROOT/'.github/workflows'
(WF/'test.yaml').write_text('''name: verification
on: [push, workflow_dispatch]
permissions:
  contents: read
jobs:
  verify:
    runs-on: ubuntu-24.04
    timeout-minutes: 20
    steps:
      - uses: actions/checkout@v6
      - uses: actions/setup-python@v6
        with:
          python-version: '3.11'
      - name: Install verification tools
        run: sudo apt-get update -qq && sudo apt-get install -y iverilog verilator yosys z3
      - run: pip install -r test/requirements.txt
      - name: Check generated firmware
        run: |
          python scripts/generate_examples.py
          git diff --exit-code -- examples fpga/demo_frames.hex fpga/demo_constants.vh
      - run: make verify
      - uses: actions/upload-artifact@v7
        if: always()
        with:
          name: verification-results
          path: |
            test/results.xml
            build/*results.xml
            build/*formal*.log
            build/*yosys.log
''')
(WF/'fpga.yaml').write_text('''name: xen10-simulation
on: [workflow_dispatch]
permissions:
  contents: read
jobs:
  fpga:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v6
      - uses: actions/setup-python@v6
        with:
          python-version: '3.11'
      - run: sudo apt-get update -qq && sudo apt-get install -y iverilog
      - run: pip install -r test/requirements.txt
      - run: make fpga-sim
''')
(WF/'gds.yaml').write_text('''name: gds
on:
  push:
    paths:
      - 'src/**'
      - 'info.yaml'
      - '.github/workflows/gds.yaml'
  workflow_dispatch:
permissions:
  contents: read
jobs:
  gds:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v6
      - name: Build CMOS5L GDS
        uses: TinyTapeout/tt-gds-action@ttihp27a
        with:
          pdk: ihp-sg13cmos5l
          tools-ref: 76fd03a5b3f83f2dedb358d35bf6daa1874f5e4c
  precheck:
    needs: gds
    runs-on: ubuntu-24.04
    steps:
      - uses: TinyTapeout/tt-gds-action/precheck@ttihp27a
        with:
          tools-ref: 76fd03a5b3f83f2dedb358d35bf6daa1874f5e4c
  gl_test:
    needs: gds
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v6
      - uses: TinyTapeout/tt-gds-action/gl_test@ttihp27a
''')
(WF/'docs.yaml').write_text('''name: documentation
on: [push, workflow_dispatch]
permissions:
  contents: read
jobs:
  docs:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v6
      - uses: actions/setup-python@v6
        with:
          python-version: '3.11'
      - name: Check repository links
        run: python scripts/check_links.py
''')
