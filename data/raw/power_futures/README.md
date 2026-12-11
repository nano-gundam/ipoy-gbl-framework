# Power futures raw data (EEX + Euronext)

Not committed: the files come from the private repo `nano-gundam/ipoy-euronext-collector`,
which collects them on GitHub Actions. Only this README is tracked (see `.gitignore`).

| Path | What | Source in the collector repo |
| --- | --- | --- |
| `power_futures.sqlite` | EEX archive: one row per trade date x contract, with volume, open interest and settlement; revision history in `observation_history` | release asset `eex-db` (replaced after every daily run) |
| `euronext-collector/data/raw/<year>/*_euronext.csv` | Euronext snapshots, every two hours | committed files in the repo |

## Refresh (from the repo root)

```
gh release download eex-db --repo nano-gundam/ipoy-euronext-collector \
    --pattern power_futures.sqlite --dir data/raw/power_futures --clobber
git -C data/raw/power_futures/euronext-collector pull
```

## Rebuild the liquidity tables

```
../.venv/bin/python -m metrics.futures_liquidity --archive data/raw/power_futures/power_futures.sqlite \
    --euronext-dir data/raw/power_futures/euronext-collector/data/raw
../.venv/bin/python -m metrics.futures_combined --archive data/raw/power_futures/power_futures.sqlite \
    --euronext-dir data/raw/power_futures/euronext-collector/data/raw
../.venv/bin/python -m metrics.futures_churn
../.venv/bin/python -m metrics.futures_depth
```
