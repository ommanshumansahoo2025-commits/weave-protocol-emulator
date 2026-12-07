.PHONY: verify unit engine rtl fpga-sim formal lint examples
verify: evidence unit engine rtl fpga-sim formal lint
unit:
	python -m pytest verification/test_tools.py verification/test_evidence.py verification/test_spi_crc.py -q
engine:
	python scripts/verify_engine.py
	python scripts/check_results.py build/engine-results.xml
rtl:
	$(MAKE) -C test
	python scripts/check_results.py test/results.xml
fpga-sim:
	python scripts/verify_fpga.py
	python scripts/check_results.py build/fpga-results.xml
formal:
	bash scripts/check_fifo.sh
lint:
	verilator --lint-only -Wall --top-module tt_um_weave src/*.v
examples:
	python scripts/generate_examples.py

.PHONY: evidence
evidence:
	python scripts/check_evidence.py
