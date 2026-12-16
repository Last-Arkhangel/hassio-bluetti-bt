from ..base_devices import BaseDeviceV2
from ..enums import AcFrequencyMode, ChargingModeBasic, DisplayMode, EcoMode
from ..fields import (
    FieldName,
    UIntField,
    DecimalField,
    DecimalAutoScaleField,
    BoolFieldV2,
    SwitchFieldV2,
    SelectField,
    NumberField,
)


class AC2A(BaseDeviceV2):
    """Bluetti AC2A.

    Register map (Modbus read 0x03 / write 0x06):

    Sensors
        102   state of charge (%), from BaseDeviceV2
        140   DC output power (W)            142   AC output power (W)
        144   DC input power (W)             146   AC input power (W)
        154   power generation (kWh / 10)
        1213  DC input voltage (V / 10)      1214  DC input current (A / 10)
        1300  AC input frequency (Hz / 10)
        1314  AC input voltage (V; / 10 if raw > 500, else raw)
        1315  AC input current (A / 10)
        1500  AC output frequency (Hz / 10)
        1511  AC output voltage (V / 10)     1512  AC output current (A / 10)

    Controls
        AC output        read 1509, write 2011  (2011 is never read!)
        DC output        2012
        DC eco           on 2014, time 2015 (1..4 h), min. power 2016 (5..10 W)
        AC eco           on 2017, time 2018 (1..4 h), min. power 2019 (10..30 W)
        charging mode    2020 (0 standard, 1 silent, 2 turbo)
        power lifting    2021
        display timeout  2067 (2 = 30 s, 3 = 1 min, 4 = 5 min, 5 = never)
        AC frequency     2210 (0 = 50 Hz, 1 = 60 Hz)
        grid adaptation  2225

    Notes
        - The device reports OFF as 0 *or* 3, so all on/off registers use the
          V2 bool/switch fields.
        - The eco minimum power registers are number fields (writes limited to 5..10 W
          for DC and 10..30 W for AC).
        - A read over a non-existent register makes the whole request fail, so only
          strictly contiguous registers are read in one request (see
          `group_contiguous_registers`), e.g. 1213-1214, 1314-1315, 1511-1512 and
          2014-2021. Single registers (1300, 1500, 1509, 2012, 2067, 2210, 2225)
          are read on their own.
    """

    supports_encrypted_writes = True

    def __init__(self, group_registers: bool = True):
        """Create the device.

        group_registers: merge contiguous registers into single read requests.
        Set to False to read every register separately (slower, but a fallback if
        block reads misbehave on a firmware).
        """
        super().__init__(
            [
                # Power
                UIntField(FieldName.DC_OUTPUT_POWER, 140),
                UIntField(FieldName.AC_OUTPUT_POWER, 142),
                UIntField(FieldName.DC_INPUT_POWER, 144),
                UIntField(FieldName.AC_INPUT_POWER, 146),
                DecimalField(FieldName.POWER_GENERATION, 154),
                # DC input (PV)
                DecimalField(FieldName.DC_INPUT_VOLTAGE, 1213, 1),
                DecimalField(FieldName.DC_INPUT_CURRENT, 1214, 1),
                # AC input
                DecimalField(FieldName.AC_INPUT_FREQUENCY, 1300, 1),
                DecimalAutoScaleField(FieldName.AC_INPUT_VOLTAGE, 1314, 1, 500),
                DecimalField(FieldName.AC_INPUT_CURRENT, 1315, 1),
                # AC output
                DecimalField(FieldName.AC_OUTPUT_FREQUENCY, 1500, 1),
                DecimalField(FieldName.AC_OUTPUT_VOLTAGE, 1511, 1),
                DecimalField(FieldName.AC_OUTPUT_CURRENT, 1512, 1),
                # State sensors
                BoolFieldV2(FieldName.AC_OUTPUT_ON, 1509, true_values=(1, 2, 4)),
                BoolFieldV2(FieldName.DC_OUTPUT_ON, 2012),
                BoolFieldV2(FieldName.POWER_LIFTING_ON, 2021),
                # Controls
                SwitchFieldV2(FieldName.CTRL_AC, 1509, write_address=2011, true_values=(1, 2, 4)),
                SwitchFieldV2(FieldName.CTRL_DC, 2012),
                SwitchFieldV2(FieldName.CTRL_ECO_DC, 2014),
                SelectField(FieldName.CTRL_ECO_TIME_MODE_DC, 2015, EcoMode),
                NumberField(FieldName.CTRL_ECO_MIN_POWER_DC, 2016, 5, 10),
                SwitchFieldV2(FieldName.CTRL_ECO_AC, 2017),
                SelectField(FieldName.CTRL_ECO_TIME_MODE_AC, 2018, EcoMode),
                NumberField(FieldName.CTRL_ECO_MIN_POWER_AC, 2019, 10, 30),
                SelectField(FieldName.CTRL_CHARGING_MODE, 2020, ChargingModeBasic),
                SwitchFieldV2(FieldName.CTRL_POWER_LIFTING, 2021),
                SelectField(FieldName.CTRL_DISPLAY_TIMEOUT, 2067, DisplayMode),
                SelectField(FieldName.CTRL_AC_FREQUENCY, 2210, AcFrequencyMode),
                SwitchFieldV2(FieldName.CTRL_GRID_SELF_ADAPTATION, 2225),
            ],
        )

        if group_registers:
            self.polling_registers = self.group_contiguous_registers(self.fields)
