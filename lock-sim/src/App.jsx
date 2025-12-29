import React, { useEffect, useMemo, useState } from 'react';

const ALGORITHMS = [
  { id: 'pedagogical', label: 'Pedagogical Multi-Entrance Lock' },
  { id: 'peterson', label: 'Peterson (2 threads)' },
  { id: 'bakery', label: 'Bakery Lock (N threads)' },
  { id: 'filter', label: 'Filter Lock (N threads)' }
];

const makeThread = (id, extra = {}) => ({
  id,
  name: `T${id}`,
  stake: 1 + Math.floor(Math.random() * 5),
  visits: 0,
  vip: Math.random() < 0.2,
  createdAt: Date.now(),
  ...extra
});

export default function App() {
  const [algo, setAlgo] = useState('pedagogical');
  const [running, setRunning] = useState(false);
  const [threadId, setThreadId] = useState(1);
  const [state, setState] = useState(() => makeInitialState());
  const [log, setLog] = useState([]);

  function makeInitialState() {
    return {
      tick: 0,
      pedagogical: {
        entrances: [[], [], [], []], // arrays of threads
        special: [],
        main: [],
        cs: [],
        admittedCount: 0,
        totalThreads: 0,
        visited: [] // thread ids that reached CS at least once
      },
      peterson: {
        a: { inCS: false, wants: false },
        b: { inCS: false, wants: false },
        turn: 'A',
        csOwner: null,
        entries: 0,
        visitsA: 0,
        visitsB: 0,
        totalThreads: 2
      },
      bakery: {
        threads: [],
        number: {},
        entering: {},
        csOwner: null,
        entries: 0,
        totalThreads: 0,
        visited: []
      },
      filter: {
        threads: [],
        level: {},
        victim: {},
        csOwner: null,
        entries: 0,
        totalThreads: 0,
        visited: []
      },
      coverageTicks: {
        pedagogical: null,
        peterson: null,
        bakery: null,
        filter: null
      }
    };
  }

  function appendLog(message, algId = algo) {
    setLog(prev => {
      const line = {
        id: prev.length + 1,
        t: new Date().toLocaleTimeString(),
        alg: algId,
        message
      };
      const next = [...prev, line];
      return next.slice(-150);
    });
  }

  // main tick
  useEffect(() => {
    if (!running) return;
    const id = setInterval(() => {
      setState(prev => stepAll(prev, appendLog));
    }, 600);
    return () => clearInterval(id);
  }, [running]);

  function stepAll(prev, logFn) {
    const next = structuredClone(prev);
    next.tick = prev.tick + 1;
    stepPedagogical(next, logFn);
    stepPeterson(next, logFn);
    stepBakery(next, logFn);
    stepFilter(next, logFn);
    return next;
  }

  function spawnThread() {
    if (algo === 'pedagogical') {
      setState(prev => {
        const next = structuredClone(prev);
        const t = makeThread(threadId);
        setThreadId(id => id + 1);
        next.pedagogical.totalThreads += 1;
        // pick an entrance 0-3
        const idx = Math.floor(Math.random() * 4);
        next.pedagogical.entrances[idx].push({
          ...t,
          entrance: idx,
          location: 'entrance'
        });
        if (t.vip) {
          // VIPs head directly to special waiting room
          next.pedagogical.special.push({ ...t, location: 'special' });
        }
        return next;
      });
      appendLog('Spawned thread into multi-entrance system');
    } else if (algo === 'bakery') {
      setState(prev => {
        const next = structuredClone(prev);
        const t = makeThread(threadId);
        setThreadId(id => id + 1);
        next.bakery.totalThreads += 1;
        next.bakery.threads.push(t);
        next.bakery.number[t.id] = 0;
        next.bakery.entering[t.id] = false;
        return next;
      });
      appendLog('Spawned bakery thread');
    } else if (algo === 'filter') {
      setState(prev => {
        const next = structuredClone(prev);
        const t = makeThread(threadId);
        setThreadId(id => id + 1);
        next.filter.totalThreads += 1;
        next.filter.threads.push(t);
        next.filter.level[t.id] = 0;
        return next;
      });
      appendLog('Spawned filter-thread');
    }
  }

  function resetAll() {
    setRunning(false);
    setState(makeInitialState());
    setLog([]);
    setThreadId(1);
  }

  const activeState = useMemo(() => state[algo], [state, algo]);

  return (
    <div className="app-root">
      <div className="app-card">
        <div className="header">
          <h1>Concurrency Lock Simulator</h1>
          <div className="controls-row">
            <button className="btn small" onClick={resetAll}>
              Reset
            </button>
            <button
              className={`btn small primary`}
              onClick={() => setRunning(r => !r)}
            >
              {running ? 'Pause' : 'Start'}
            </button>
            <button className="btn small" onClick={spawnThread}>
              Spawn thread
            </button>
          </div>
        </div>

        <div className="tabs">
          {ALGORITHMS.map(a => (
            <button
              key={a.id}
              className={`tab-btn ${algo === a.id ? 'active' : ''}`}
              onClick={() => setAlgo(a.id)}
            >
              {a.label}
            </button>
          ))}
        </div>

        <div className="sim-layout">
          <div className="panel">
            {algo === 'pedagogical' && (
              <PedagogicalView
                state={state.pedagogical}
                coverageTick={state.coverageTicks.pedagogical}
              />
            )}
            {algo === 'peterson' && (
              <PetersonView
                state={state.peterson}
                coverageTick={state.coverageTicks.peterson}
              />
            )}
            {algo === 'bakery' && (
              <BakeryView
                state={state.bakery}
                coverageTick={state.coverageTicks.bakery}
              />
            )}
            {algo === 'filter' && (
              <FilterView
                state={state.filter}
                coverageTick={state.coverageTicks.filter}
              />
            )}
          </div>
          <div className="panel">
            <h2>Activity Log</h2>
            <div className="small-text" style={{ marginBottom: 4 }}>
              Tick: {state.tick}
            </div>
            <div className="log">
              {log.map(line => (
                <div key={line.id} className="log-line">
                  <span className="time">[{line.t}]</span>
                  <span className="alg">{line.alg}</span>{' '}
                  <span className="msg">{line.message}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

// ---- Algorithm stepping logic ----

function recordVisitGeneric(state, algoKey, threadId) {
  const cov = state.coverageTicks;
  const s = state[algoKey];
  if (!s || s.totalThreads === 0) return;
  if (!s.visited.includes(threadId)) {
    s.visited.push(threadId);
  }
  if (s.visited.length >= s.totalThreads && cov[algoKey] == null) {
    cov[algoKey] = state.tick;
  }
}

function recordVisitPeterson(state, which) {
  const cov = state.coverageTicks;
  const s = state.peterson;
  if (which === 'A') s.visitsA += 1;
  if (which === 'B') s.visitsB += 1;
  if (s.visitsA > 0 && s.visitsB > 0 && cov.peterson == null) {
    cov.peterson = state.tick;
  }
}

function stepPedagogical(state, log) {
  const s = state.pedagogical;

  // flow from 4 entrances into main room
  s.entrances.forEach((lane, idx) => {
    if (lane.length > 0) {
      const t = lane.shift();
      t.location = 'main';
      s.main.push(t);
      log(`Entrance ${idx + 1} → main: ${t.name}`, 'pedagogical');
    }
  });

  // capacity 1 ⇒ mutual exclusion: at most one thread in the CS at any time
  const capacity = 1;
  const candidates = [];

  // VIPs first
  while (candidates.length < capacity && s.special.length > 0) {
    const t = s.special.shift();
    candidates.push(t);
  }

  // fill from main
  while (candidates.length < capacity && s.main.length > 0) {
    const t = s.main.shift();
    candidates.push(t);
  }

  if (candidates.length === 0) {
    return;
  }

  s.cs = [];
  for (const t of candidates) {
    s.admittedCount += 1;
    t.visits = (t.visits || 0) + 1;
    t.location = 'cs';
    s.cs.push(t);
    recordVisitGeneric(state, 'pedagogical', t.id);
    log(`CS admit: ${t.name}`, 'pedagogical');
  }
}

function stepPeterson(state, log) {
  const s = state.peterson;
  // very simplified: alternate A and B respecting "turn"
  if (!s.csOwner) {
    if (s.turn === 'A') {
      s.csOwner = 'A';
      s.a.inCS = true;
      s.b.inCS = false;
      s.turn = 'B';
      s.entries += 1;
      recordVisitPeterson(state, 'A');
      log('Peterson: A enters CS, sets turn=B', 'peterson');
    } else {
      s.csOwner = 'B';
      s.b.inCS = true;
      s.a.inCS = false;
      s.turn = 'A';
      s.entries += 1;
      recordVisitPeterson(state, 'B');
      log('Peterson: B enters CS, sets turn=A', 'peterson');
    }
  } else {
    // current owner leaves
    log(`Peterson: ${s.csOwner} leaves CS`, 'peterson');
    s.a.inCS = false;
    s.b.inCS = false;
    s.csOwner = null;
  }
}

function stepBakery(state, log) {
  const s = state.bakery;
  if (s.threads.length === 0) return;

  if (!s.csOwner) {
    // assign ticket to all with zero
    const maxTicket =
      Object.values(s.number).reduce((m, v) => Math.max(m, v), 0) || 0;
    let ticket = maxTicket + 1;
    s.threads.forEach(t => {
      if (!s.number[t.id]) {
        s.number[t.id] = ticket++;
      }
    });
    // pick smallest (ticket, id)
    let candidate = null;
    for (const t of s.threads) {
      const num = s.number[t.id];
      if (!num) continue;
      if (
        !candidate ||
        num < s.number[candidate.id] ||
        (num === s.number[candidate.id] && t.id < candidate.id)
      ) {
        candidate = t;
      }
    }
    if (candidate) {
      s.csOwner = candidate.id;
      s.entries += 1;
      candidate.visits = (candidate.visits || 0) + 1;
      recordVisitGeneric(state, 'bakery', candidate.id);
      log(
        `Bakery: ${candidate.name} with ticket ${s.number[candidate.id]} enters CS`,
        'bakery'
      );
    }
  } else {
    // owner leaves and ticket cleared
    const leavingId = s.csOwner;
    const t = s.threads.find(th => th.id === leavingId);
    if (t) {
      log(`Bakery: ${t.name} leaves CS`, 'bakery');
    }
    s.number[leavingId] = 0;
    s.csOwner = null;
  }
}

function stepFilter(state, log) {
  const s = state.filter;
  const { threads, level } = s;
  const n = threads.length;
  if (n === 0) return;

  if (!s.csOwner) {
    // Increment levels gradually, at most one level per tick.
    for (const t of threads) {
      if ((level[t.id] ?? 0) < n - 1) {
        level[t.id] = (level[t.id] ?? 0) + 1;
      }
    }

    // Choose thread with highest level (tie-break by id)
    let chosen = null;
    for (const t of threads) {
      if (level[t.id] === n - 1) {
        if (
          !chosen ||
          level[t.id] > level[chosen.id] ||
          (level[t.id] === level[chosen.id] && t.id < chosen.id)
        ) {
          chosen = t;
        }
      }
    }
    if (chosen) {
      s.csOwner = chosen.id;
      s.entries += 1;
      chosen.visits = (chosen.visits || 0) + 1;
      recordVisitGeneric(state, 'filter', chosen.id);
      log(`Filter: ${chosen.name} passes all levels and enters CS`, 'filter');
    }
  } else {
    const leavingId = s.csOwner;
    const t = threads.find(th => th.id === leavingId);
    if (t) {
      log(`Filter: ${t.name} leaves CS`, 'filter');
    }
    level[leavingId] = 0;
    s.csOwner = null;
  }
}

// ---- Views ----

function PedagogicalView({ state, coverageTick }) {
  return (
    <>
      <h2>Pedagogical Multi-Entrance Lock</h2>
      <p className="small-text">
        Four entrances feed a crowded waiting room; a special VIP room has a direct guide to
        the critical section. On each tick, some threads flow in and a batch enters the CS.
      </p>
      <div>
        {state.entrances.map((lane, idx) => (
          <div key={idx} className="lane-row">
            <div className="lane-label">Entrance {idx + 1}</div>
            <div className="lane-strip">
              {lane.map(t => (
                <span key={t.id} className="thread-badge">
                  {t.name}
                </span>
              ))}
            </div>
          </div>
        ))}
        <div className="lane-row">
          <div className="lane-label">Special room</div>
          <div className="lane-strip">
            {state.special.map(t => (
              <span key={t.id} className="thread-badge vip">
                {t.name}
              </span>
            ))}
          </div>
        </div>
        <div className="lane-row">
          <div className="lane-label">Main waiting</div>
          <div className="lane-strip">
            {state.main.map(t => (
              <span key={t.id} className="thread-badge">
                {t.name}
              </span>
            ))}
          </div>
        </div>
        <div className="lane-row">
          <div className="lane-label">Critical section</div>
          <div className="lane-strip">
            {state.cs.map(t => (
              <span key={t.id} className="thread-badge cs">
                {t.name}
              </span>
            ))}
          </div>
        </div>
      </div>
      <div className="metrics-row" style={{ marginTop: 8 }}>
        <div className="metric-pill">Total admitted: {state.admittedCount}</div>
        <div className="metric-pill">Currently waiting: {state.main.length}</div>
        <div className="metric-pill">
          Coverage: {state.visited.length}/{state.totalThreads}
        </div>
        {coverageTick != null && (
          <div className="metric-pill">All visited by tick {coverageTick}</div>
        )}
      </div>
    </>
  );
}

function PetersonView({ state, coverageTick }) {
  return (
    <>
      <h2>Peterson Lock (2 Threads)</h2>
      <p className="small-text">
        Two threads take turns based on the <code>turn</code> variable while both express
        interest with their flags. This guarantees mutual exclusion, deadlock freedom, and
        starvation freedom.
      </p>
      <div className="lane-row">
        <div className="lane-label">Thread A</div>
        <div className="lane-strip">
          <span className={`thread-badge ${state.csOwner === 'A' ? 'cs' : ''}`}>
            A {state.csOwner === 'A' ? 'in CS' : ''}
          </span>
        </div>
      </div>
      <div className="lane-row">
        <div className="lane-label">Thread B</div>
        <div className="lane-strip">
          <span className={`thread-badge ${state.csOwner === 'B' ? 'cs' : ''}`}>
            B {state.csOwner === 'B' ? 'in CS' : ''}
          </span>
        </div>
      </div>
      <div className="metrics-row" style={{ marginTop: 8 }}>
        <div className="metric-pill">Turn: {state.turn}</div>
        <div className="metric-pill">Entries: {state.entries}</div>
        <div className="metric-pill">
          Coverage:{' '}
          {(state.visitsA > 0 ? 1 : 0) + (state.visitsB > 0 ? 1 : 0)}/
          {state.totalThreads}
        </div>
        {coverageTick != null && (
          <div className="metric-pill">All visited by tick {coverageTick}</div>
        )}
      </div>
    </>
  );
}

function BakeryView({ state, coverageTick }) {
  return (
    <>
      <h2>Bakery Lock (N Threads)</h2>
      <p className="small-text">
        Threads take numbers like at a bakery. Lowest ticket wins; ties are broken by thread
        id. This generalizes mutual exclusion, and is starvation-free (tickets always advance).
      </p>
      {state.threads.map(t => (
        <div key={t.id} className="lane-row">
          <div className="lane-label">{t.name}</div>
          <div className="lane-strip">
            <span
              className={`thread-badge ${
                state.csOwner === t.id ? 'cs' : ''
              }`}
            >
              #{state.number[t.id] || '-'}
            </span>
          </div>
        </div>
      ))}
      <div className="metrics-row" style={{ marginTop: 8 }}>
        <div className="metric-pill">
          In CS:{' '}
          {state.csOwner
            ? state.threads.find(t => t.id === state.csOwner)?.name
            : 'none'}
        </div>
        <div className="metric-pill">Entries: {state.entries}</div>
        <div className="metric-pill">
          Coverage: {state.visited.length}/{state.totalThreads}
        </div>
        {coverageTick != null && (
          <div className="metric-pill">All visited by tick {coverageTick}</div>
        )}
      </div>
    </>
  );
}

function FilterView({ state, coverageTick }) {
  return (
    <>
      <h2>Filter Lock (N Threads)</h2>
      <p className="small-text">
        Threads climb through levels; at each level a <code>victim</code> gives others a
        chance first. Eventually exactly one thread passes all levels into the critical
        section.
      </p>
      {state.threads.map(t => (
        <div key={t.id} className="lane-row">
          <div className="lane-label">{t.name}</div>
          <div className="lane-strip">
            <span
              className={`thread-badge ${
                state.csOwner === t.id ? 'cs' : ''
              }`}
            >
              level={state.level[t.id] ?? 0}
            </span>
          </div>
        </div>
      ))}
      <div className="metrics-row" style={{ marginTop: 8 }}>
        <div className="metric-pill">
          In CS:{' '}
          {state.csOwner
            ? state.threads.find(t => t.id === state.csOwner)?.name
            : 'none'}
        </div>
        <div className="metric-pill">Entries: {state.entries}</div>
        <div className="metric-pill">
          Coverage: {state.visited.length}/{state.totalThreads}
        </div>
        {coverageTick != null && (
          <div className="metric-pill">All visited by tick {coverageTick}</div>
        )}
      </div>
    </>
  );
}

