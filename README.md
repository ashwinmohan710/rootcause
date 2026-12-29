# RootCause

Something may be wrong in a chemical plant. Watch the sensors, make your call, then see what the model thinks and what really happened.

![Plant diagram with the A feed lit up as the likely source of a lost feed](docs/board.png)

Twelve shifts of 48 hours each. Press Play or drag the timeline. When the model raises an alarm, the parts of the plant that pushed it toward its answer turn red, and a ticket names the likely fault, what to check next and which sensors it is looking at. Click any part to see its own readings.

## How it works

- Every 15 minutes the model looks at the last hour of 52 sensors and valves. For each it takes how far the average and the spread sit from healthy operation.
- A random forest (scikit-learn) picks between normal operation and 17 faults. It only raises an alarm above a score learned from healthy runs kept out of training.
- SHAP values show which sensors pushed the score, and those are added up per piece of equipment.
- The model score is the forest's vote share. It is not a calibrated probability.

## How often it is right

Measured on 10 test simulations per fault that were never used in training. The test set is separate from the 12 shifts in the app.

- Across all 20 faults, 75% of checks made at least an hour after the fault began named it correctly.
- On healthy runs, 1.4% of checks raised a false alarm.
- Faults 3, 9 and 15 barely move the sensors in this data. The model is not taught them, and it misses them.
- Faults 10, 12, 16 and 20 are weaker than the rest (33% to 73%).
- Naming a fault usually takes one to four hours from when it starts.

Per fault numbers are in `data/metrics.json`.

## Limits

This is a simulated plant, not data from a real one. The "check this next" notes are mine, written from each fault's definition, and are not operating procedures. Faults 16 to 20 are unpublished disturbances, so there is nothing specific to check.

## Run it

    python -m venv .venv && . .venv/bin/activate
    pip install -r requirements.txt
    (cd web && npm install && npm run build)
    uvicorn rootcause.server:app

Open http://127.0.0.1:8000. The trained model is in the repository.

## Train it again

Download the four `.RData` files from [Harvard Dataverse](https://doi.org/10.7910/DVN/6C3JR1) (about 1.4 GB), then:

    python -m scripts.train path/to/folder

The training files are too large to load whole on a small machine, so `scripts/rdata.py` streams them and keeps only the runs it needs.

## Tests

    pip install -r requirements-dev.txt
    pytest && ruff check .
    (cd web && npm test)

## Data

Rieth, Amsel, Tran and Cook (2017), Additional Tennessee Eastman Process Simulation Data for Anomaly Detection Evaluation, Harvard Dataverse. The process is described in Downs and Vogel (1993). `data/cases.npz` holds the 12 test runs shown in the app.
