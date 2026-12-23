# Contributing

Start small: add a verified source, one working task or one reproducible trial.

## Add a project

Edit `dist/catalog.json`. Use an official repository or project page, a concise task description, a checked date and an accurate status: `native`, `planned` or `watch`. Only use `native` after an environment runs locally, accepts new actions and exposes a real task checker. Include all external dependencies and asset terms before redistribution.

## Add an adapter

Keep installation instructions and pinned dependencies under `adapters/<project>/`. Download upstream assets into ignored `.local/`, rather than copying a third-party repository into this project. Provide a screen interface, reset with an explicit seed, bounded actions, observations, an original task outcome and an exportable action record. Preserve upstream attribution. Explain which work the adapter performs automatically.

## Add a trial

Follow `docs/TRIAL_PROTOCOL.md`. Name the actual agent and interface, include failures and assistance, and attach the raw record, recording and replay result. Controller demonstrations are welcome when labeled as such.

## Validate changes

Run `npm test`, syntax-check changed JavaScript, and replay affected records. For native changes, run the pinned AutoBio reference replay and inspect the browser UI. Test both static replay and local live modes. Do not publish hidden credentials, local environments or downloaded upstream assets.
