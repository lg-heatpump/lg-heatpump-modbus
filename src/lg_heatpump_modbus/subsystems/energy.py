"""Lifetime energy counters (input registers, 0x04, undocumented by LG).

On the HM091MR R32 monobloc, the counters occupy protocol input registers
37–50 (one-based documentation addresses 38–51). They start at protocol
addresses 37, 39, 41, 43 and 49 (documentation addresses 38, 40, 42, 44 and
50); each value uses two registers with the high word first, as in the
fixture. Other units may place the block differently or not serve it at all.
One other unit was verified with each counter starting one register later:
38, 40, 42, 44 and 50. Select that layout explicitly on ``LgHeatPump``.
"""

from __future__ import annotations

from ..data_model import LgComponent, energy_counter


class Energy(LgComponent):
    """Lifetime energy counters, read in one block."""

    register_space = "input"
    register_ranges = ((37, 50),)

    total_energy_usage = energy_counter(
        37,
        description="Total electrical energy used, heating, cooling and hot water",
    )
    """Total electrical energy used, in kWh."""

    heating_energy_usage = energy_counter(
        39,
        description="Electrical energy used for space heating",
    )
    """Electrical energy used for space heating, in kWh."""

    cooling_energy_usage = energy_counter(
        41,
        description="Electrical energy used for space cooling",
    )
    """Electrical energy used for space cooling, in kWh."""

    dhw_energy_usage = energy_counter(
        43,
        description="Electrical energy used for domestic hot water",
    )
    """Electrical energy used for domestic hot water, in kWh."""

    total_heat_production = energy_counter(
        49,
        description="Total heat produced, heating, cooling and hot water",
    )
    """Total heat produced, in kWh."""
