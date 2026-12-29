import { useEffect, useState } from "react";
import { Diagram } from "./Diagram.tsx";
import { clock, openingIndex, verdict, type Answer, type Plant, type Shift, type Why } from "./plant.ts";
import { Trace } from "./Trace.tsx";

type Score = { you: boolean; model: boolean };

const get = <T,>(url: string): Promise<T> => fetch(url).then((r) => (r.ok ? r.json() : Promise.reject(new Error(`${r.status}`))));

export function App() {
  const [plant, setPlant] = useState<Plant | null>(null);
  const [number, setNumber] = useState(1);
  const [shift, setShift] = useState<Shift | null>(null);
  const [index, setIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [why, setWhy] = useState<Why | null>(null);
  const [picked, setPicked] = useState<string | null>(null);
  const [guess, setGuess] = useState("");
  const [answer, setAnswer] = useState<Answer | null>(null);
  const [scores, setScores] = useState<Record<number, Score>>({});
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    get<Plant>("/api/plant").then(setPlant).catch(() => setFailed(true));
  }, []);

  useEffect(() => {
    let stale = false;
    setShift(null);
    setWhy(null);
    setAnswer(null);
    setGuess("");
    setPicked(null);
    setPlaying(false);
    get<Shift>(`/api/shift/${number}`)
      .then((data) => {
        if (stale) return;
        setShift(data);
        setIndex(openingIndex(data.checks));
      })
      .catch(() => setFailed(true));
    return () => void (stale = true);
  }, [number]);

  const check = shift?.checks[Math.min(index, shift.checks.length - 1)];

  useEffect(() => {
    if (!check) return;
    let stale = false;
    get<Why>(`/api/shift/${number}/why?sample=${check.sample}`)
      .then((data) => !stale && setWhy(data))
      .catch(() => setFailed(true));
    return () => void (stale = true);
  }, [number, check?.sample]);

  useEffect(() => {
    if (!playing || !shift) return;
    if (index >= shift.checks.length - 1) return setPlaying(false);
    const timer = setTimeout(() => setIndex(index + 1), 90);
    return () => clearTimeout(timer);
  }, [playing, index, shift]);

  if (failed) return <p className="loading">The server did not answer. Reload to try again.</p>;
  if (!plant || !shift || !check) return <p className="loading">Reading the shift log.</p>;

  const zIndex = Math.floor((check.sample - 1) / 2);
  const reveal = async () => {
    const truth = await get<Answer>(`/api/shift/${number}/answer`);
    setAnswer(truth);
    setScores((all) => (all[number] ? all : { ...all, [number]: { you: guess !== "" && Number(guess) === truth.fault, model: verdict(shift.checks) === truth.fault } }));
  };
  const marks = Object.values(scores);
  const sensorRows = picked ? plant.sensors.map((s, i) => ({ ...s, i })).filter((s) => s.equipment === picked) : [];
  const alarm = why && why.call !== 0;

  return (
    <main>
      <header>
        <h1>RootCause</h1>
        <p>Something may be wrong in this chemical plant. Find it before you look at the answer.</p>
        <nav aria-label="Shifts">
          {Array.from({ length: plant.shifts }, (_, i) => i + 1).map((n) => (
            <button key={n} className={n === number ? "on" : ""} onClick={() => setNumber(n)} aria-label={`Shift ${n}`}>
              {n}
              {scores[n] && <i className={scores[n].you ? "hit" : "miss"} />}
            </button>
          ))}
        </nav>
      </header>

      <section className="plant">
        <div className="scroll">
          <Diagram blame={why?.blame ?? {}} selected={picked} onPick={(key) => setPicked(key === picked ? null : key)} />
        </div>
        <p className="swipe">Swipe the diagram to see the whole plant.</p>
        <div className="timeline">
          <button className="play" onClick={() => { if (index >= shift.checks.length - 1) setIndex(0); setPlaying(!playing); }}>
            {playing ? "Pause" : "Play"}
          </button>
          <span className="time">Hour {clock(check.sample)}</span>
          <div className="strip">
            <svg viewBox={`0 0 ${shift.checks.length} 10`} preserveAspectRatio="none">
              {shift.checks.map((c, i) => <rect key={i} x={i} width="1.05" height="10" className={i > index ? "later" : c.call ? "bad" : "ok"} />)}
              {answer?.onset_sample && <rect className="onset" x={(answer.onset_sample - 20) / 5} width="0.8" height="10" />}
            </svg>
            <input type="range" min={0} max={shift.checks.length - 1} value={index} aria-label="Time in the shift" onChange={(e) => { setPlaying(false); setIndex(Number(e.target.value)); }} />
          </div>
        </div>
        {picked ? (
          <div className="sensors">
            <h2>{plant.equipment[picked]} readings</h2>
            {sensorRows.map((s) => (
              <div key={s.i} className="reading">
                <span>{s.name}</span>
                <b>{shift.latest[s.i][zIndex]} {s.unit}</b>
                <Trace values={shift.z[s.i]} upTo={zIndex} />
              </div>
            ))}
          </div>
        ) : (
          <p className="hint">Click any part of the plant to see its sensors. Red shows how much each part pushed the model toward its answer.</p>
        )}
      </section>

      <aside>
        <div className={alarm ? "ticket alarm" : "ticket"}>
          <h2>{alarm ? "Likely fault" : "No alarm"}</h2>
          {why && alarm ? (
            <>
              <p className="name">{why.name}</p>
              <div className="meter"><span style={{ width: `${why.confidence * 100}%` }} /></div>
              <p className="sure">Model score {Math.round(why.confidence * 100)} out of 100</p>
              <h3>Check this next</h3>
              <p>{why.check}</p>
              <h3>What it is looking at</h3>
              {why.evidence.map((e) => (
                <button key={e.sensor} className="evidence" onClick={() => setPicked(plant.sensors[e.sensor].equipment)}>
                  <span>{plant.sensors[e.sensor].name}</span>
                  <small>{Math.abs(e.z) >= 2 ? `${e.z > 0 ? "high" : "low"}, ${Math.abs(e.z)} sd` : e.swing >= 1.5 ? "swinging" : "slightly off"}</small>
                  <Trace values={shift.z[e.sensor]} upTo={zIndex} />
                </button>
              ))}
            </>
          ) : (
            <p>Nothing has cleared the alarm level at this hour. Press Play or drag the timeline.</p>
          )}
        </div>

        <div className="call">
          <h2>Your call</h2>
          <select value={guess} onChange={(e) => setGuess(e.target.value)} disabled={!!answer} aria-label="Your guess">
            <option value="">Pick a cause</option>
            {plant.faults.map((f) => <option key={f.fault} value={f.fault}>{f.name}</option>)}
          </select>
          <button className="reveal" onClick={reveal} disabled={!!answer}>Reveal the answer</button>
          {answer && (
            <div className="truth">
              <p><b>{answer.name}.</b> {answer.onset_sample ? `It began at hour ${clock(answer.onset_sample)}.` : ""}</p>
              <p>{scores[number]?.you ? "You got it." : guess ? "Your guess missed." : "You did not guess."} {verdict(shift.checks) === answer.fault ? "The model got it." : "The model missed it."}</p>
              {!answer.covered && <p>This one leaves the sensors looking normal, so the model was never taught it.</p>}
            </div>
          )}
          {marks.length > 0 && <p className="tally">You {marks.filter((m) => m.you).length} of {marks.length}. Model {marks.filter((m) => m.model).length} of {marks.length}.</p>}
        </div>
      </aside>

      <section className="record">
        <h2>How often the model is right</h2>
        <p>
          Tested on {plant.metrics.test_runs_per_fault} separate simulation runs per fault. After a fault had run for an hour it was named correctly on {Math.round(plant.metrics.overall * 100)}% of checks across all 20 faults.
          On healthy runs, {(plant.metrics.false_alarm * 100).toFixed(1)}% of checks raised a false alarm.
        </p>
        <div className="bars">
          {plant.metrics.faults.map((m) => (
            <div key={m.fault} title={plant.faults[m.fault].name}>
              <span style={{ height: `${m.right * 100}%` }} />
              <small>{m.fault}</small>
            </div>
          ))}
        </div>
        <p className="source">Fault numbers along the bottom. Data: Tennessee Eastman process simulations published by Rieth and others (2017). This is a simulated plant.</p>
      </section>
    </main>
  );
}
