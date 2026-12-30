"""Run InkyDisplay against the real EL133UF1 (13.3") driver and a simulated panel.

The controller's stall detection depends on how the inky driver waits on BUSY
and what it warns about, which a hand-written fake cannot track across driver
upgrades. Only the hardware edges (GPIO, SPI, EEPROM) are replaced here.
"""

import time
from typing import Any

import pytest
from inky_image_display_controller.display import InkyDisplay
from PIL import Image

el133 = pytest.importorskip("inky.inky_el133uf1", reason="needs the rpi extra")

_WAVEFORM_S = 0.5


class _SimulatedPanel:
    """BUSY as measured on hardware: active-low, and resting LOW after power-off."""

    def __init__(self) -> None:
        self.busy_until = 0.0
        self.powered_off = False
        self.powered_off_mid_refresh = False

    def get_value(self, _pin: Any) -> Any:
        busy = self.powered_off or time.monotonic() < self.busy_until
        return el133.Value.INACTIVE if busy else el133.Value.ACTIVE

    def set_value(self, _pin: Any, _value: Any) -> None:
        """Ignore output pins; commands arrive through ``command``."""

    def command(self, command: int, _cs: Any = None, _data: Any = None) -> None:
        if command == el133.EL133UF1_PON:
            self.powered_off = False
        elif command == el133.EL133UF1_DRF:
            self.busy_until = time.monotonic() + _WAVEFORM_S
        elif command == el133.EL133UF1_POF:
            self.powered_off_mid_refresh |= time.monotonic() < self.busy_until
            self.powered_off = True


@pytest.mark.asyncio
async def test_healthy_refresh_succeeds_and_powers_off_after_the_waveform(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(el133.eeprom, "read_eeprom", lambda **_kwargs: None)
    panel = _SimulatedPanel()
    driver: Any = el133.Inky(gpio=panel)
    monkeypatch.setattr(driver, "setup", lambda: None)
    monkeypatch.setattr(driver, "_send_command", panel.command)
    display = InkyDisplay(_display=driver, max_refresh_attempts=1, busy_poll_interval_s=0.01)

    # Raises DisplayError if the driver's post-power-off timeout counts as a stall.
    await display.show_image(Image.new("RGB", (1600, 1200)))

    # Powering off mid-refresh can latch the panel until its power is pulled.
    assert panel.powered_off
    assert not panel.powered_off_mid_refresh
