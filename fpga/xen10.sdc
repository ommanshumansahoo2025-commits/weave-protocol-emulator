create_clock -name clk50 -period 20.000 [get_ports clk50]
derive_clock_uncertainty
# Asynchronous external sources terminate at explicit input synchronizers.
set_false_path -from [get_ports {sw[*] emergency_stop host_sclk host_mosi host_cs_n}]
set_false_path -from [get_ports {proto[*]}]
# Probe pins and status LEDs are asynchronous outputs, not a clocked host bus.
set_false_path -to [get_ports {led[*] host_miso proto[*]}]
