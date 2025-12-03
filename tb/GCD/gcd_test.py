from pathlib import Path
from typing import List
from dataclasses import dataclass
import sys

tb_dir = Path(__file__).resolve().parent
sys.path.append(str(tb_dir.parent))

import cocotb
from common.runner import (
    Runner,
    FileConfig,
    BuildConfig,
    root_dir,
    DEFAULT_BUILD_CONFIG,
)
from common import read_filelist

import random


GCD_FILE_CONFIG = FileConfig(
    name="GCD",
    sources=read_filelist(f"{root_dir}/tb/GCD/gcd.f", base_path=root_dir),
    top_design="GCD",
    # includes=[f"{root_dir}/rtl/"],
)

GCD_RUNNER = Runner(
    file_config=GCD_FILE_CONFIG,
    build_config=DEFAULT_BUILD_CONFIG,
    current_dir=tb_dir
)

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, FallingEdge, Timer, ClockCycles

@cocotb.test()
async def basic_test(dut):
    cocotb.start_soon(Clock(dut.clock, 10, units="ns").start())

    # Reset
    dut.reset.value = 1
    await ClockCycles(dut.clock, 2)
    dut.reset.value = 0
    await RisingEdge(dut.clock)

    async def do_gcd(a, b):
        dut.io_value1.value = a
        dut.io_value2.value = b
        dut.io_loadingValues.value = 1
        await RisingEdge(dut.clock)
        dut.io_loadingValues.value = 0
        await RisingEdge(dut.clock) # Add an extra cycle to let values settle
        
        timeout_cycles = 100_000
        cycles_waited = 0
        while dut.io_outputValid.value == 0:
            await RisingEdge(dut.clock)
            cycles_waited += 1
            if cycles_waited > timeout_cycles:
                raise AssertionError(f"Timeout: GCD did not become valid after {timeout_cycles} cycles for inputs ({a}, {b})")
        
        calculated_gcd = dut.io_outputGCD.value
        expected_gcd = _gcd_python(a, b)
        cocotb.log.info(f"GCD({a}, {b}): DUT={calculated_gcd}, Expected={expected_gcd}")
        assert calculated_gcd == expected_gcd, f"GCD({a}, {b}): Expected {expected_gcd}, got {calculated_gcd}"
    
    # Python GCD function for verification
    def _gcd_python(a, b):
        while b:
            a, b = b, a % b
        return a

    # Test cases
    await do_gcd(48, 18)  # Expected 6
    await do_gcd(101, 103) # Expected 1
    await do_gcd(36, 12)  # Expected 12
    await do_gcd(0, 5)   # Expected 5 (or 0 depending on definition, but typically max(a,b) if one is zero)
    await do_gcd(7, 0)   # Expected 7
    await do_gcd(0, 0)   # Expected 0 (or 0)
    await do_gcd(9999, 1111) # Expected 1111

    await ClockCycles(dut.clock, 10) # Wait a bit more



if __name__ =="__main__":
    GCD_RUNNER.test("gcd_test")