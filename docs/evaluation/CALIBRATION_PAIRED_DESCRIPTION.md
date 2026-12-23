# Post-hoc calibration pair description

This analysis was added after all twelve frozen calibration attempts were finalized, visually inspected and independently replayed. It adds no trials, retries or score changes. Both methods already retain conversation and use the same built-in OLS/inverse-prediction controls. This is not ScienceCUA.

The generator `scripts/build_calibration_paired_analysis.py` requires exact complete, reviewed cohorts and a merged snapshot equal to a fresh load of those sources. It binds the output to the comparison SHA256, frozen master plan and cohort review hashes. Policy notes remain private; only note update counts and median lengths are copied. Missing paired times remain unobserved. No cost or unverified underlying model identity is inferred.

Differences are note minus direct. Requested Sol time differences by seed501/502/503 are +49.977/−8.554/+55.755 seconds; request differences +3/−9/+1. Requested Terra time differences are +61.946/+48.280/−138.543 seconds; request differences +1/−2/−28. Both conditions pass in all six pairs. Paired median time differences are +49.977s for Sol and +48.280s for Terra; median request differences +1 and −2. These are medians of per-seed differences, not differences of the group medians.

Notes are slower in four pairs and faster in two. Three known-task pairs per requested identifier and deterministic order do not identify a causal method effect or a general speed ranking. No significance test or population-level interval is reported. Terra/direct503 uses20 lab actions versus16 in the other runs and62 policy requests; the preserved record shows an initially below-reference sample and subsequent preparation of another well. This is a post-hoc trajectory observation, not a prespecified recovery endpoint.

Public outputs: `dist/research/calibration-paired-description.json`, `dist/media/calibration-paired-differences.png` and its SHA-bound provenance JSON. 
