# Can a brief pause change tube placement?

[Inspect the five schedules](https://haochengwang23.github.io/SkydivetoLab/results.html#descent-wait) · [50 runs](../dist/research/descent-wait-20261220.json) · [Original lift series](RACK_CLEARANCE.md)

Scene 1507 failed at 58 mm despite no rack contact during horizontal travel. We moved a short interval of stillness from one end of that motion to the other. Each condition adds either 100 or 250 physics steps (2 ms per step) to the original schedule. The controller holds its last command. The simulated tube can still move. We match the added time only. Changes to the state can affect later path lengths.

| Extra hold | Passes | XY error before descent, mm | First destination contact in descent, step | Height at submission, mm |
|---|---:|---:|---:|---:|
| None | 9/10 | 7.299 | 62 | 860.315 |
| Before travel, 200 ms | 10/10 | 0.991 | 133 | 829.805 |
| After travel, 200 ms | 10/10 | 7.301 | 62 | 829.893 |
| Before travel, 500 ms | 10/10 | 1.604 | 85 | 829.804 |
| After travel, 500 ms | 9/10 | 7.300 | 62 | 870.392 |

The last three columns describe scene 1507 at 58 mm. With no extra hold or either post-travel hold, first contact occurred 124 ms into lowering. Only the shorter post-travel hold delivered the tube. The horizontal distance and first contact step alone do not distinguish these outcomes. We have no evidence that a fixed delay will help new scenes.

## Controls

Ten paths cover the 58 mm lift on all eight previous scenes (1501–1508) and 57 and 59 mm on 1507. We chose that scene after observing its reversal. The nine initially passing paths continued to pass in all four variants. Ten baseline replays reproduce the previous records exactly. The post-travel conditions match the baseline through horizontal transfer and the pre-travel conditions through the lift before its pause. The timing variants rotate by seed and height. We count contact between the tube body and target rack at each physics step of lowering. Intervals include both endpoints, starting from step one. No clock reversal or cap–body gap over one meter occurred. The native check still requires horizontal error below 15 mm and height strictly between 829 and 831 mm.

Run the verifier directly or install AutoBio as in the [lift experiments](LIFT_HEIGHT.md) for new local simulations.

```sh
python3 scripts/verify_descent_wait.py
out=$(mktemp -d)
MUJOCO_GL=egl python3 scripts/descent_wait.py "$out"
python3 scripts/verify_descent_wait.py "$out/runs"
```
