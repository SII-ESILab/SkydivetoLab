# Connected scientific environments

Status checked December 16, 2026.

| Environment | Available integration | Status |
| --- | --- | --- |
| AutoBio | Original dual-arm pipetting and thermal-cycler task, controllers and checks | Reference runs pass |
| LabUtopia | Bottle pickup and beaker-transport task ports in MuJoCo | Reference runs pass; actual Skydive bottle trials pass |
| Labimus | Balance preparation from the published workflow | Partial; failed tare retained in record |
| LabOSBench | Seven SEM/XRD/EDS/SPM workflows | Original interfaces and frontend checks connected |
| LabDojo | Public workflow descriptions listed in catalog | Full simulator not connected |
| EmbodiedLab | Source listed in catalog | Adapter planned |
| SafeLab | Project listed in catalog | Watching source release |

Task-port scenes and Panda controllers are local implementations, with source-specific criteria and assistance disclosed. They are not original upstream simulator scores. Source URLs and check dates are maintained in dist/catalog.json.

The actual Skydive service connects through the unofficial Freefall v0.4.2 client. Screen-only trial details are in AGENT_OPTIONS.md. No model weights or service are distributed here.

Isaac Sim 5.1 installed on the GPU server and completed 20 World physics steps. Selected original LabUtopia source/assets are hash-verified. Rendering and an original LabUtopia task are not yet validated; this does not block the working MuJoCo demonstrations.
