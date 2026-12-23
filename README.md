# The first life of the continual learner

The checkpoint of `studies/continual_mind/` (branch `continual-mind/one-life`) after 10,240 moments in each of its two workers, and its log. This branch holds nothing else, so that the code's history
stays small; it can be deleted when a later checkpoint takes its place.

```bash
git clone -b continual-mind/one-life https://github.com/sunghunkwag/rsi-metaforge-core && cd rsi-metaforge-core
git clone --depth 1 -b continual-mind/first-life https://github.com/sunghunkwag/rsi-metaforge-core runs/first-life
pip install -r studies/continual_mind/requirements.txt
python -m studies.continual_mind --life runs/first-life --minutes 60        # goes on where it stopped
```

`checkpoint.pkl` is read with pickle: use it only from here. SHA-256 `2f9bbada92fba4a606d5889244336414447fb172680a453d339479ac2b5b2c2a`.
