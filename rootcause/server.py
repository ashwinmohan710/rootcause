from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from rootcause import diagnose
from rootcause.process import EQUIPMENT, FAULTS, SENSORS

app = FastAPI(title="RootCause")


@app.get("/api/plant")
def plant() -> dict:
    return {
        "equipment": EQUIPMENT,
        "sensors": SENSORS,
        "faults": [{"fault": number, "name": name} for number, (name, _) in FAULTS.items()],
        "shifts": len(diagnose.SHIFTS),
        "metrics": diagnose.metrics,
    }


def _known(function, *args) -> dict:
    try:
        return function(*args)
    except KeyError as error:
        raise HTTPException(404, "no such shift or time") from error


@app.get("/api/shift/{number}")
def shift(number: int) -> dict:
    return _known(diagnose.shift_view, number)


@app.get("/api/shift/{number}/why")
def why(number: int, sample: int) -> dict:
    return _known(diagnose.why, number, sample)


@app.get("/api/shift/{number}/answer")
def answer(number: int) -> dict:
    return _known(diagnose.answer, number)


WEB = diagnose.ROOT / "web" / "dist"
if WEB.exists():
    app.mount("/", StaticFiles(directory=WEB, html=True))
