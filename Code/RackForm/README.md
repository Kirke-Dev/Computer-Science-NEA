# RackForm

RackForm analyses exercise movement from MediaPipe pose landmarks, counts repetitions with a configurable state machine, scores threshold and endpoint criteria, and selects prioritised warnings.

## Run the component integration demo

From this directory:

```bash
python src/main.py --demo
```

The demo uses simulated landmarks and does not require a camera or MediaPipe. It checks the analyser interface, 3D angle calculation, guard-group transitions, repetition counting, scoring, warning selection and warning priority.

For a fast timing check:

```bash
python src/main.py --demo --demo-delay 0
```

## Run live camera analysis

Use **CPython 3.12** for this version of RackForm. The project pins MediaPipe 0.10.14 because the analyser uses its `mp.solutions.pose` API; that release provides CPython wheels through 3.12, not 3.13. Install the packages in `requirements.txt`, then run:

```bash
python src/main.py --exercise test --target-reps 8 --weight 60
```

`--target-reps` is optional. Without it, the set continues until the user presses **Q** in the video window. `--weight` is optional and is recorded in the end-of-set record in kilograms. A DANGER warning ends the set immediately. The camera then remains in a safety-monitoring state, repeating the DANGER warning at its configured interval until all DANGER conditions clear or the user presses Q. The current form score is shown while a repetition is in progress.

To select another exercise, pass its JSON path or a JSON filename in `exercises/templates`:

```bash
python src/main.py --exercise exercises/templates/exercise_template.json
```

## Exercise configuration

Each exercise JSON defines:

- the joint angles and MediaPipe landmark triplets;
- the repetition state sequence and guard groups;
- threshold faults, severity, hysteresis, trigger delay and scoring weight;
- endpoint measurements, targets, tolerances and scoring weights.

`guard_hysteresis_degrees` defaults to 5 degrees and `phase_timeout_seconds` defaults to 10 seconds. The supplied templates set both explicitly. A phase timeout records an incomplete attempt in `RepStateMachine.reps`; it does not count towards completed repetitions.

The configured landmark visibility minimum is 0.75. It is intentionally kept at the stricter project setting rather than changed to the 0.5 value in the earlier analysis document.

## Scoring and retained data

`measurement_tracker.py` is the shared measurement adapter for both threshold and endpoint criteria. It validates angles and timestamps, tracks sample coverage, and rejects intervals longer than `MAX_SAMPLE_GAP_SECONDS`. Endpoint criteria additionally retain their minimum and maximum angle; threshold criteria retain accumulated violation duration and the previous active state.

The violation tracker stores no per-fault episode history. It uses `Threshold.active_since` to include the trigger-delay period once a fault is confirmed, then accumulates reliable intervals. A gap up to and including `MAX_SAMPLE_GAP_SECONDS` preserves the previous threshold state and is counted as continuous; a longer gap resets threshold state and is excluded from observed and violation duration. The One Euro filter follows the same gap rule: it retains filter history through a short missing sample and reinitialises from the next valid angle after a long gap. The live analyser passes one timestamp to the filter, threshold checks, repetition state machine and scorer.

The set accumulator stores aggregate score and recurring-issue statistics rather than every score result. The state machine retains the repetition records because they are useful for session review and incomplete-attempt diagnostics. Each completed repetition prints its individual criterion scores so a low overall score can be traced to a particular threshold or endpoint. The in-repetition score is labelled provisional because endpoint criteria may not yet have reached their target extrema until the movement is complete.

For the Bicep Curl template, the final `idle` transition now requires the filtered elbow angle to exceed 150 degrees (the configured 145-degree guard plus the 5-degree transition margin). Previously the state machine completed the rep just above 145 degrees, before the bottom endpoint's 150-degree target could be reached. The two torso thresholds also use a 0.2-second confirmation delay and 3-degree hysteresis to avoid scoring a single noisy frame as a sustained fault. These are template settings; custom exercise thresholds still need to be tuned against their measured angles.

The scripted `--demo` deliberately injects threshold violations to exercise warning selection. Its low form score is expected and is not a clean-form benchmark.

Post-set grades use explicit default boundaries: A* (90–100), A (80–89), B (70–79), C (60–69), D (50–59), E (40–49), and F (below 40). The analysis document requires A*–F grading but does not specify numerical boundaries, so these are project defaults rather than values taken from the specification.

No user profile, personal data, video, or permanent session database is written by this version. The end-of-set record is printed and returned in memory only. The live window displays the active warning, and DANGER ends the set in software, but there are no physical LED, buzzer, OLED or voice drivers. Persistent accounts, secure session history, HTML exercise creation, video replay, and full-set video recording are also not implemented in this directory.

The live loop displays its measured frame rate, but the 15 FPS Raspberry Pi target and 10 updates-per-second UI requirement have not been verified on a Raspberry Pi 5. Camera accuracy, mount positioning and physical enclosure safety require testing with the actual hardware.

## Tests

Run the automated tests:

```bash
python -m unittest discover -s tests -v
```

Then run the integrated demo at both delays:

```bash
python src/main.py --demo --demo-delay 0
python src/main.py --demo --demo-delay 0.6
```

The demo can verify the software path with simulated inputs, but not Raspberry Pi frame rate, camera accuracy, or physical warning hardware.
