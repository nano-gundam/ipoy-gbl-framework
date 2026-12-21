# ipoy-gbl-framework

## App: GBL market screen (PW04)

The app shows the screen's results: the return and risk back-test, a profile for each country
with its five gate verdicts, the Market Analysis checklists, the historical Gate 2 indicators,
futures liquidity, and the threshold table the verdicts use. It reads only files that are already in this
repository, so you do not need any data download or password.

### First time

You need Git and Python 3.12.

```
git clone https://github.com/nano-gundam/ipoy-gbl-framework.git
cd ipoy-gbl-framework
python -m venv .venv
```

Turn on the environment:

- macOS, Linux or WSL: `source .venv/bin/activate`
- Windows (PowerShell): `.venv\Scripts\Activate.ps1`

Then install the packages:

```
pip install -r requirements.txt
```

### Start it

With the environment turned on, from the repository folder:

```
streamlit run app/streamlit_app.py
```

Your browser opens at http://localhost:8501. If it does not, open that address yourself.
To stop the app, press Ctrl+C in the terminal.

### Get the latest numbers

```
git pull
pip install -r requirements.txt
```

Then start the app again.

### Notes

- The app runs only on your own computer. Other people cannot open your link.
- The KYOS line (Spain and SE3) is an external check from the KYOS Capture Rate Index. It uses
  a different definition from ours and is not used in any gate.
- Futures volumes are exchange-cleared only (EEX and Euronext). Bilateral (OTC) trading is not included.
