"""
kitControl:LeadLagRuntime with Counter Runtime Feedback
--------------------------------------------------------
A demonstration of the kitControl:LeadLagRuntime component sequencing four
chillers, with a user-configurable rotation time.

Runtime feedback comes from one kitControl Counter per chiller. A Counter
only counts while its chiller is commanded ON and holds its value while the
chiller is OFF, so LeadLagRuntime always reads the accumulated runtime of the
inactive units when it picks the next one to start. No latch is needed.

For simulation purposes the default 'maxRuntime' is short (20 seconds). In a
real application it would be much longer, such as 40 hours, to even out
wear on the equipment.

Graph:
- 'Chiller_Enable' drives the LeadLagRuntime 'in' slot. An Or of the four
  chiller commands is its 'feedback'.
- A MultiVibrator pulses every 5 seconds into a OneShot ('TimerPulse').
- Per chiller, an And of TimerPulse and that chiller's command drives the
  Counter's 'countUp'; 'Count_Increment_Value' (5) is the countIncrement, so
  the count is seconds of runtime.
- Each Counter output is linked straight to the matching 'runtimeA'..'runtimeD'
  slot through a StatusNumericToRelTime conversion link, and to a
  'Chiller_X_Runtime' writable for display.
- 'Rotate_Seconds' times 1000 ('Calc_MaxRuntime_ms') is converted to RelTime
  and linked to 'maxRuntime'.
- The LeadLagRuntime outputs outA..outD command the four chillers.
- Units: maxRuntime gets Rotate_Seconds x 1000, while the runtime counters
  are converted unscaled. Confirm in Workbench that both land in the same
  RelTime units before reusing this pattern.
"""

import os
import argparse
import sys

# Per instructions, append to sys.path to find bog_builder
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "src")))
from bog_builder import BogFolderBuilder


def main():
    """
    Main function to build and save the advanced LeadLagRuntime Counter simulation.
    """
    parser = argparse.ArgumentParser(
        description="Build a .bog file to simulate a 4-chiller LeadLagRuntime with Counters and correct latching logic."
    )
    parser.add_argument(
        "-o",
        "--output_dir",
        default="examples",
        help="Output directory for the .bog file.",
    )
    args = parser.parse_args()

    builder = BogFolderBuilder("LeadLagRuntime_Latch_Fixed", debug=True)

    print("--- Creating Top-Level I/O Components ---")

    # --- Inputs & Outputs (at the root level) ---
    builder.add_boolean_writable("Chiller_Enable", default_value=False)

    chiller_names = ["A", "B", "C", "D"]
    for chiller in chiller_names:
        builder.add_boolean_writable(f"Chiller_{chiller}_Cmd")
        builder.add_numeric_writable(f"Chiller_{chiller}_Runtime")

    builder.add_numeric_const("Rotate_Seconds", properties={"value": 30.0})

    # --- Logic Components (organized inside a sub-folder) ---
    print("\n--- Creating Logic Components inside 'Logic' sub-folder ---")
    builder.start_sub_folder("Logic")

    lead_lag_properties = {
        "numberOutputs": 4,
        "maxRuntime": "20s",
        "feedbackDelay": "10s",
        "clearAlarmTime": "1m",
    }
    builder.add_lead_lag_runtime("Chiller_LeadLag", properties=lead_lag_properties)

    builder.add_or("Feedback_Or")
    builder.add_multi_vibrator("OneSecondTimer", period_ms="5s")
    builder.add_one_shot("TimerPulse")
    builder.add_numeric_const("Count_Increment_Value", properties={"value": 5.0})
    builder.add_numeric_const("Const_1000_ms", properties={"value": 1000.0})
    builder.add_multiply("Calc_MaxRuntime_ms")

    # --- Runtime Accumulation and Latching Logic ---
    for chiller in chiller_names:
        builder.add_counter(f"Chiller_{chiller}_RuntimeCounter")
        builder.add_and(f"Chiller_{chiller}_IncrementGate")

    builder.end_sub_folder()

    print("\n--- Wiring Components ---")

    builder.add_link("Chiller_Enable", "out", "Chiller_LeadLag", "in")
    builder.add_link("Chiller_A_Cmd", "out", "Feedback_Or", "inA")
    builder.add_link("Chiller_B_Cmd", "out", "Feedback_Or", "inB")
    builder.add_link("Chiller_C_Cmd", "out", "Feedback_Or", "inC")
    builder.add_link("Chiller_D_Cmd", "out", "Feedback_Or", "inD")
    builder.add_link("Feedback_Or", "out", "Chiller_LeadLag", "feedback")
    builder.add_link("OneSecondTimer", "out", "TimerPulse", "in")

    for chiller in chiller_names:
        builder.add_link(
            f"Chiller_LeadLag", f"out{chiller}", f"Chiller_{chiller}_Cmd", "in16"
        )
        builder.add_link("TimerPulse", "out", f"Chiller_{chiller}_IncrementGate", "inA")
        builder.add_link(
            f"Chiller_{chiller}_Cmd", "out", f"Chiller_{chiller}_IncrementGate", "inB"
        )
        builder.add_link(
            f"Chiller_{chiller}_IncrementGate",
            "out",
            f"Chiller_{chiller}_RuntimeCounter",
            "countUp",
        )
        builder.add_link(
            "Count_Increment_Value",
            "out",
            f"Chiller_{chiller}_RuntimeCounter",
            "countIncrement",
        )
        builder.add_link(
            f"Chiller_{chiller}_RuntimeCounter",
            "out",
            "Chiller_LeadLag",
            f"runtime{chiller}",
            link_type="b:ConversionLink",
            converter_type="conv:StatusNumericToRelTime",
        )
        builder.add_link(
            f"Chiller_{chiller}_RuntimeCounter",
            "out",
            f"Chiller_{chiller}_Runtime",
            "in16",
        )

    builder.add_link("Rotate_Seconds", "out", "Calc_MaxRuntime_ms", "inA")
    builder.add_link("Const_1000_ms", "out", "Calc_MaxRuntime_ms", "inB")

    builder.add_link(
        "Calc_MaxRuntime_ms",
        "out",
        "Chiller_LeadLag",
        "maxRuntime",
        link_type="b:ConversionLink",
        converter_type="conv:StatusNumericToRelTime",
    )

    bog_filename = "lead_lag_runtime_block.bog"
    output_path = os.path.join(args.output_dir, bog_filename)
    os.makedirs(args.output_dir, exist_ok=True)
    builder.save(output_path)

    print(
        f"\nSuccessfully created Niagara .bog file at: {os.path.abspath(output_path)}"
    )
    print("Drag this file into Niagara Workbench to test the corrected logic.")


if __name__ == "__main__":
    main()
