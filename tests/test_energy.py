"""Undocumented lifetime energy counters on selected heat-pump models."""

from __future__ import annotations

from typing import Literal, cast

import pytest
from modbus_connection import IllegalDataAddressError, ModbusTimeoutError
from modbus_connection.mock import MockModbusUnit

from lg_heatpump_modbus import (
    THERMA_V_ENERGY,
    THERMA_V_SINGLE_CIRCUIT_ENERGY,
    LgHeatPump,
    ModelDefinition,
)

ENERGY_REGISTERS = {
    37: 0x0007,
    38: 0xDD99,
    39: 0x0005,
    40: 0xE671,
    41: 0x0000,
    42: 0x0000,
    43: 0x0001,
    44: 0xF728,
    45: 0x0000,
    46: 0x0000,
    47: 0x0000,
    48: 0x0000,
    49: 0x0019,
    50: 0x6270,
}


async def test_energy_counters_decode_as_kilowatt_hours(
    unit: MockModbusUnit,
) -> None:
    unit.input.update(ENERGY_REGISTERS)
    pump = LgHeatPump(unit, model=THERMA_V_ENERGY)

    await pump.async_update_readings()

    assert pump.energy.total_energy_usage == pytest.approx(515.481)
    assert pump.energy.heating_energy_usage == pytest.approx(386.673)
    assert pump.energy.cooling_energy_usage == 0.0
    assert pump.energy.dhw_energy_usage == pytest.approx(128.808)
    assert pump.energy.total_heat_production == pytest.approx(1663.6)


@pytest.mark.parametrize("model", [THERMA_V_ENERGY, THERMA_V_SINGLE_CIRCUIT_ENERGY])
async def test_shifted_energy_layout_decodes_capture_and_reads_correct_block(
    unit: MockModbusUnit, model: ModelDefinition
) -> None:
    counters = {38: 1_063_997, 40: 834_785, 42: 0, 44: 229_212, 50: 3_144_893}
    for address, value in counters.items():
        unit.input[address] = value >> 16
        unit.input[address + 1] = value & 0xFFFF
    pump = LgHeatPump(unit, model=model, energy_layout="shifted")

    report = await pump.async_update_readings()

    assert report.ok
    assert pump.energy.total_energy_usage == pytest.approx(1063.997)
    assert pump.energy.heating_energy_usage == pytest.approx(834.785)
    assert pump.energy.cooling_energy_usage == 0.0
    assert pump.energy.dhw_energy_usage == pytest.approx(229.212)
    assert pump.energy.total_heat_production == pytest.approx(3144.893)
    assert pump.energy.require_metadata_for("total_heat_production").address == 50
    assert (unit.read_events[-1].address, unit.read_events[-1].count) == (38, 14)


async def test_shifted_layout_respects_excluded_counters(unit: MockModbusUnit) -> None:
    unit.input.update({50: 0x0030, 51: 0x003D})
    pump = LgHeatPump(
        unit,
        model=THERMA_V_ENERGY,
        energy_layout="shifted",
        excluded_datapoints=[
            "total_energy_usage",
            "heating_energy_usage",
            "cooling_energy_usage",
            "dhw_energy_usage",
        ],
    )

    await pump.async_update_readings()

    assert pump.energy.total_heat_production == pytest.approx(3145.789)
    assert (unit.read_events[-1].address, unit.read_events[-1].count) == (50, 2)


def test_shifted_layout_requires_energy_enabled_model(unit: MockModbusUnit) -> None:
    with pytest.raises(ValueError, match="requires an energy-enabled model"):
        LgHeatPump(unit, energy_layout="shifted")


def test_unknown_energy_layout_is_rejected(unit: MockModbusUnit) -> None:
    with pytest.raises(ValueError, match="Unknown energy layout"):
        LgHeatPump(
            unit,
            model=THERMA_V_ENERGY,
            energy_layout=cast(Literal["hm091mr", "shifted"], "invalid"),
        )


async def test_a_unit_refusing_energy_counters_keeps_other_readings(
    unit: MockModbusUnit,
) -> None:
    pump = LgHeatPump(unit, model=THERMA_V_ENERGY)
    unit.fail_read(37, IllegalDataAddressError(), register_type="input")

    report = await pump.async_update_readings()

    assert report.updated == ["sensors", "states"]
    assert set(report.failed) == {"energy"}
    assert pump.sensors.outdoor_temperature == -4.2
    assert pump.energy.total_energy_usage is None


async def test_a_silent_energy_block_times_out_without_stopping_other_readings(
    unit: MockModbusUnit,
) -> None:
    pump = LgHeatPump(unit, model=THERMA_V_ENERGY)
    unit.fail_read(37, ModbusTimeoutError(), register_type="input")

    report = await pump.async_update_readings()

    assert report.updated == ["sensors", "states"]
    assert set(report.failed) == {"energy"}
    assert pump.sensors.outdoor_temperature == -4.2
    assert pump.energy.total_energy_usage is None
