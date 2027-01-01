# The newest checkpoint of the liquid mind

Its program lives on the branch `liquid-mind/one-mind`, in `studies/liquid_mind`. From a checkout of that branch, with this branch checked out in `FOLDER`:

```bash
python -m studies.liquid_mind.carry together FOLDER runs/liquid_mind/mind.pkl && python -m studies.liquid_mind
```

The parts are a Python pickle; `mind.json` holds the sha256 of the whole.

`older_CHAPTER.pkl` are minds of earlier chapters without their lives. What a new world costs them is asked under the program of today:

```bash
python -m studies.liquid_mind.unmet live runs/liquid_mind/mind.pkl OUT.pkl --older FOLDER/older_CHAPTER.pkl
```
