# The newest checkpoint of the liquid mind

Its program lives on the branch `liquid-mind/one-mind`, in `studies/liquid_mind`. From a checkout of that branch, with this branch checked out in `FOLDER`:

```bash
python -m studies.liquid_mind.carry together FOLDER runs/liquid_mind/mind.pkl && python -m studies.liquid_mind
```

The parts are a Python pickle; `mind.json` holds the sha256 of the whole.
