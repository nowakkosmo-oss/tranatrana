# tranatrana
Jag ska träna 


## Machine Doctor

A prototype that turns bearing vibration data into a status and a recommendation for an operator.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/streamlit run machine_doctor.py
```

The app runs on the small files in `data/features/`, so you do not need to download the raw data.

- [Data and sources](docs/data.md)
- [Validation results and limitations](docs/results.md)
- Run the tests: `.venv/bin/python -m unittest`
