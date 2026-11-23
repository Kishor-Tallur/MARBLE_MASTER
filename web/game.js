(() => {
  "use strict";

  const SIZE = 7;
  const HINT_LIMIT = 10;
  const STORAGE_KEY = "marble-masters.web.english-classic.v1";
  const BEST_KEY = "marble-masters.web.best.v1";
  const DIRECTIONS = [[-1, 0], [1, 0], [0, -1], [0, 1]];
  const VALID = [];
  for (let row = 0; row < SIZE; row += 1) {
    for (let col = 0; col < SIZE; col += 1) {
      if (row >= 2 && row <= 4 || col >= 2 && col <= 4) {
        VALID.push(row * SIZE + col);
      }
    }
  }
  const VALID_SET = new Set(VALID);
  const MOVES = [];
  for (const source of VALID) {
    const row = Math.floor(source / SIZE);
    const col = source % SIZE;
    for (const [dr, dc] of DIRECTIONS) {
      const jumpedRow = row + dr;
      const jumpedCol = col + dc;
      const destinationRow = row + 2 * dr;
      const destinationCol = col + 2 * dc;
      if (jumpedRow < 0 || jumpedRow >= SIZE || jumpedCol < 0 || jumpedCol >= SIZE
        || destinationRow < 0 || destinationRow >= SIZE
        || destinationCol < 0 || destinationCol >= SIZE) continue;
      const jumped = jumpedRow * SIZE + jumpedCol;
      const destination = destinationRow * SIZE + destinationCol;
      if (VALID_SET.has(jumped) && VALID_SET.has(destination)) {
        MOVES.push({ source, jumped, destination });
      }
    }
  }

  const CANONICAL_COORDINATES = [
    [[1, 3], [2, 3], [3, 3]], [[2, 1], [2, 2], [2, 3]],
    [[0, 2], [1, 2], [2, 2]], [[0, 4], [0, 3], [0, 2]],
    [[2, 3], [2, 2], [2, 1]], [[2, 0], [2, 1], [2, 2]],
    [[2, 4], [1, 4], [0, 4]], [[2, 6], [2, 5], [2, 4]],
    [[3, 2], [2, 2], [1, 2]], [[0, 2], [1, 2], [2, 2]],
    [[3, 0], [3, 1], [3, 2]], [[3, 2], [2, 2], [1, 2]],
    [[3, 4], [2, 4], [1, 4]], [[0, 4], [1, 4], [2, 4]],
    [[3, 6], [3, 5], [3, 4]], [[3, 4], [2, 4], [1, 4]],
    [[5, 2], [4, 2], [3, 2]], [[4, 0], [4, 1], [4, 2]],
    [[4, 2], [3, 2], [2, 2]], [[1, 2], [2, 2], [3, 2]],
    [[3, 2], [3, 3], [3, 4]], [[4, 4], [3, 4], [2, 4]],
    [[1, 4], [2, 4], [3, 4]], [[4, 6], [4, 5], [4, 4]],
    [[4, 3], [4, 4], [4, 5]], [[6, 4], [5, 4], [4, 4]],
    [[3, 4], [4, 4], [5, 4]], [[6, 2], [6, 3], [6, 4]],
    [[6, 4], [5, 4], [4, 4]], [[4, 5], [4, 4], [4, 3]],
    [[4, 3], [5, 3], [6, 3]],
  ];
  const canonicalMoves = CANONICAL_COORDINATES.map(([from, over, to]) => ({
    source: from[0] * SIZE + from[1],
    jumped: over[0] * SIZE + over[1],
    destination: to[0] * SIZE + to[1],
  }));
  const canonicalStates = new Map();
  function transformPosition(position, symmetry) {
    let row = Math.floor(position / SIZE);
    let col = position % SIZE;
    if (symmetry >= 4) col = SIZE - 1 - col;
    for (let rotation = 0; rotation < symmetry % 4; rotation += 1) {
      [row, col] = [col, SIZE - 1 - row];
    }
    return row * SIZE + col;
  }
  for (let symmetry = 0; symmetry < 8; symmetry += 1) {
    const transformedMoves = canonicalMoves.map((move) => ({
      source: transformPosition(move.source, symmetry),
      jumped: transformPosition(move.jumped, symmetry),
      destination: transformPosition(move.destination, symmetry),
    }));
    let canonicalState = new Set(VALID.filter((position) => position !== 24));
    canonicalStates.set(stateKey(canonicalState), transformedMoves);
    for (let i = 0; i < transformedMoves.length; i += 1) {
      applyMoveToSet(canonicalState, transformedMoves[i]);
      const key = stateKey(canonicalState);
      if (!canonicalStates.has(key)) canonicalStates.set(key, transformedMoves.slice(i + 1));
    }
  }

  const board = document.querySelector("#board");
  const boardHoles = new Map();
  const moveCountElement = document.querySelector("#moves-count");
  const marbleCountElement = document.querySelector("#marbles-count");
  const hintCountElement = document.querySelector("#hints-remaining");
  const hintDots = document.querySelector("#hint-dots");
  const hintButton = document.querySelector("#hint-button");
  const undoButton = document.querySelector("#undo-button");
  const restartButton = document.querySelector("#restart-button");
  const solutionButton = document.querySelector("#solution-button");
  const timerElement = document.querySelector("#timer");
  const tipText = document.querySelector("#tip-text");
  const boardStateLabel = document.querySelector("#board-state-label");
  const turnIndicator = document.querySelector("#turn-indicator");
  const toastElement = document.querySelector("#toast");
  const soundToggle = document.querySelector("#sound-toggle");
  const modal = document.querySelector("#modal");

  const initialState = new Set(VALID.filter((position) => position !== 24));
  let state = new Set(initialState);
  let selected = null;
  let hintedMove = null;
  let history = [];
  let moveCount = 0;
  let hintsRemaining = HINT_LIMIT;
  let elapsedSeconds = 0;
  let startedAt = performance.now();
  let finished = false;
  let solving = false;
  let playbackTimer = null;
  let playbackQueue = [];
  let worker = null;
  let solvePromise = null;
  let pendingSolveReject = null;
  let solveGeneration = 0;
  let toastTimer = null;
  let audioContext = null;
  let muted = safeRead("marble-masters.web.muted.v1", false) === true;
  let sessionBest = safeRead(BEST_KEY, null);
  let lastMoved = null;
  let lastTimerDisplay = -1;

  if (!sessionBest || !Number.isInteger(sessionBest.moves) || !Number.isFinite(sessionBest.seconds)) {
    sessionBest = null;
  }

  function safeRead(key, fallback) {
    try {
      const value = localStorage.getItem(key);
      return value === null ? fallback : JSON.parse(value);
    } catch (error) {
      console.warn(`Could not read saved game setting "${key}".`, error);
      return fallback;
    }
  }

  function stateKey(positions) {
    return [...positions].sort((a, b) => a - b).join(",");
  }

  function applyMoveToSet(positions, move) {
    positions.delete(move.source);
    positions.delete(move.jumped);
    positions.add(move.destination);
  }

  function legalMoves(positions) {
    return MOVES.filter((move) =>
      positions.has(move.source)
      && positions.has(move.jumped)
      && !positions.has(move.destination));
  }

  function encodePosition(position) {
    return [Math.floor(position / SIZE), position % SIZE];
  }

  function positionLabel(position) {
    const [row, col] = encodePosition(position);
    return `row ${row + 1}, column ${col + 1}`;
  }

  function buildBoard() {
    board.innerHTML = `
      <defs>
        <linearGradient id="woodGradient" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stop-color="#714b32"/>
          <stop offset=".48" stop-color="#593b29"/>
          <stop offset="1" stop-color="#4f3426"/>
        </linearGradient>
        <linearGradient id="holeGradient" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#211712"/>
          <stop offset="1" stop-color="#34231a"/>
        </linearGradient>
        <radialGradient id="marbleGradient" cx=".32" cy=".22" r=".82">
          <stop offset="0" stop-color="#84efff"/>
          <stop offset=".24" stop-color="#36c8ed"/>
          <stop offset=".72" stop-color="#12a6d7"/>
          <stop offset="1" stop-color="#0879ac"/>
        </radialGradient>
        <radialGradient id="selectedGradient" cx=".3" cy=".2" r=".85">
          <stop offset="0" stop-color="#fff0bd"/>
          <stop offset=".32" stop-color="#ffd166"/>
          <stop offset="1" stop-color="#cc8c2f"/>
        </radialGradient>
        <filter id="marbleShadow" x="-.5" y="-.4" width="2" height="2">
          <feGaussianBlur in="SourceAlpha" stdDeviation="3" result="blur"/>
          <feOffset dy="4" result="offset"/>
          <feComponentTransfer><feFuncA type="linear" slope=".45"/></feComponentTransfer>
          <feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge>
        </filter>
        <pattern id="woodGrain" width="160" height="75" patternUnits="userSpaceOnUse" patternTransform="rotate(-4)">
          <path d="M0 12 C40 8 95 17 160 10 M-20 37 C35 31 90 42 180 34 M0 64 C52 58 112 69 160 61"
                fill="none" stroke="#d3a27a" stroke-opacity=".055" stroke-width="2"/>
        </pattern>
      </defs>
      <rect x="11" y="11" width="538" height="538" rx="28" fill="url(#woodGradient)" stroke="#b37a4c" stroke-opacity=".72" stroke-width="2"/>
      <rect x="17" y="17" width="526" height="526" rx="24" fill="url(#woodGrain)" opacity=".8"/>
      <rect x="23" y="23" width="514" height="514" rx="20" fill="none" stroke="#e2b183" stroke-opacity=".13"/>`;

    for (const position of VALID) {
      const row = Math.floor(position / SIZE);
      const col = position % SIZE;
      const x = 70 + col * 70;
      const y = 70 + row * 70;
      const group = document.createElementNS("http://www.w3.org/2000/svg", "g");
      group.setAttribute("class", "board-hole");
      group.setAttribute("data-hole", String(position));
      group.setAttribute("transform", `translate(${x} ${y})`);
      group.setAttribute("role", "button");
      group.setAttribute("tabindex", "0");
      group.setAttribute("aria-pressed", "false");
      group.innerHTML = `
        <circle class="hole-rim" r="26"/>
        <circle class="hole-well" r="21"/>
        <circle class="landing-ring" r="17"/>
        <circle class="selection-ring" r="27"/>
        <circle class="marble-shadow" cx="1" cy="3" r="17"/>
        <circle class="marble-core" r="17"/>
        <ellipse class="marble-highlight" cx="-5.5" cy="-7" rx="5.6" ry="3.7"/>
        <path class="marble-shine" d="M-11 5 Q-8 13 0 13"/>`;
      group.addEventListener("click", () => handleHoleClick(position));
      group.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          handleHoleClick(position);
        }
      });
      board.append(group);
      boardHoles.set(position, group);
    }
  }

  function render() {
    const destinations = selected === null
      ? new Set()
      : new Set(legalMoves(state).filter((move) => move.source === selected).map((move) => move.destination));

    for (const [position, group] of boardHoles) {
      const occupied = state.has(position);
      group.classList.toggle("occupied", occupied);
      group.classList.toggle("selected", position === selected);
      group.classList.toggle("legal", destinations.has(position));
      group.classList.toggle("hint-source", hintedMove?.source === position);
      group.classList.toggle("hint-destination", hintedMove?.destination === position);
      group.classList.toggle("just-moved", lastMoved === position && occupied);
      group.setAttribute("aria-pressed", String(position === selected));
      const contents = occupied ? "marble" : "empty hole";
      const action = occupied ? "Select marble" : "Empty hole";
      group.setAttribute("aria-label", `${action}, ${positionLabel(position)}; ${contents}`);
    }

    moveCountElement.textContent = String(moveCount).padStart(2, "0");
    marbleCountElement.textContent = String(state.size);
    hintCountElement.textContent = String(hintsRemaining);
    hintButton.disabled = hintsRemaining <= 0 || solving || finished || playbackTimer !== null;
    hintButton.querySelector("span:nth-child(2)").textContent =
      hintsRemaining > 0 ? solving ? "Finding a path…" : "Show me a hint" : "No hints left";
    undoButton.disabled = history.length === 0 || solving || finished || playbackTimer !== null;
    restartButton.disabled = solving;
    solutionButton.disabled = solving || finished;
    solutionButton.querySelector("b").textContent = playbackTimer === null ? "Watch a solution" : "Stop playback";
    solutionButton.querySelector("small").textContent =
      playbackTimer === null ? "See one full path" : "Pause the playback";
    document.querySelector("#hints-remaining").setAttribute(
      "aria-label",
      `${hintsRemaining} of ${HINT_LIMIT} hints remaining`,
    );
    hintDots.replaceChildren(...Array.from({ length: HINT_LIMIT }, (_, index) => {
      const dot = document.createElement("span");
      dot.className = `hint-dot${index >= hintsRemaining ? " used" : ""}`;
      return dot;
    }));

    boardStateLabel.textContent = finished
      ? "TRIAL COMPLETE"
      : playbackTimer !== null ? "SOLUTION IN PROGRESS" : selected !== null ? "CHOOSE A GREEN HOLE" : "READY WHEN YOU ARE";
    turnIndicator.textContent = String(Math.min(moveCount + 1, 31)).padStart(2, "0");
    updateStarProgress();
    saveGame();
  }

  function updateStarProgress() {
    const stars = moveCount <= 31 ? 3 : moveCount <= 34 ? 2 : moveCount <= 40 ? 1 : 0;
    document.querySelectorAll(".star-tier").forEach((tier, index) => {
      tier.classList.toggle("reached", !finished && stars >= 3 - index);
    });
  }

  function handleHoleClick(position) {
    if (finished || solving || playbackTimer !== null) return;
    if (state.has(position)) {
      const options = legalMoves(state).filter((move) => move.source === position);
      if (options.length === 0) {
        selected = null;
        hintedMove = null;
        render();
        showToast("That marble has no legal jump.", true);
        playSound("error");
        tipText.textContent = "Choose a marble with a clear jump ahead.";
        return;
      }
      selected = position;
      hintedMove = null;
      tipText.textContent = `Choose a glowing green hole for the marble at ${positionLabel(position)}.`;
      playSound("select");
      render();
      return;
    }

    if (selected === null) {
      showToast("Select a marble first. Legal holes will glow green.");
      return;
    }
    const move = legalMoves(state).find(
      (candidate) => candidate.source === selected && candidate.destination === position,
    );
    if (!move) {
      showToast("Not quite — choose one of the glowing green holes.", true);
      playSound("error");
      return;
    }
    performMove(move);
  }

  function performMove(move) {
    history.push({ state: [...state], moveCount });
    applyMoveToSet(state, move);
    moveCount += 1;
    selected = null;
    hintedMove = null;
    lastMoved = move.destination;
    window.setTimeout(() => {
      lastMoved = null;
      render();
    }, 420);
    tipText.textContent = `Nice jump. ${state.size} ${state.size === 1 ? "marble remains" : "marbles remain"}.`;
    playSound("move");
    render();
    if (legalMoves(state).length === 0) finishGame();
  }

  function undoMove() {
    if (!history.length || solving || playbackTimer !== null) return;
    const wasFinished = finished;
    finished = false;
    const previous = history.pop();
    state = new Set(previous.state);
    moveCount = previous.moveCount;
    selected = null;
    hintedMove = null;
    lastMoved = null;
    tipText.textContent = "Move undone. Take another look at the board.";
    playSound("button");
    if (wasFinished) {
      startedAt = performance.now();
      updateTimer();
    }
    render();
  }

  function restartGame() {
    solveGeneration += 1;
    if (worker) {
      worker.terminate();
      worker = null;
    }
    if (pendingSolveReject) {
      pendingSolveReject(new Error("Search canceled because the board restarted."));
      pendingSolveReject = null;
    }
    solvePromise = null;
    solving = false;
    stopPlayback();
    state = new Set(initialState);
    history = [];
    moveCount = 0;
    hintsRemaining = HINT_LIMIT;
    elapsedSeconds = 0;
    startedAt = performance.now();
    selected = null;
    hintedMove = null;
    lastMoved = null;
    finished = false;
    solving = false;
    tipText.textContent = "Select a marble. Legal landing holes will glow green.";
    playSound("button");
    removeResult();
    render();
    updateTimer();
    showToast("Fresh board, fresh perspective. Your 10 hints are back.");
  }

  function getCanonicalSolution() {
    const solution = canonicalStates.get(stateKey(state));
    return solution === undefined ? null : solution;
  }

  function askWorkerToSolve() {
    if (solvePromise) return solvePromise;
    solvePromise = new Promise((resolve, reject) => {
      try {
        if (!worker) {
          worker = new Worker("solver-worker.js");
          worker.addEventListener("error", (event) => {
            reject(new Error(event.message || "The puzzle solver could not start."));
            pendingSolveReject = null;
            solvePromise = null;
          });
        }
        const handleMessage = (event) => {
          worker.removeEventListener("message", handleMessage);
          pendingSolveReject = null;
          solvePromise = null;
          if (event.data.error) reject(new Error(event.data.error));
          else resolve(event.data.solution);
        };
        pendingSolveReject = reject;
        worker.addEventListener("message", handleMessage);
        worker.postMessage({ occupied: [...state] });
      } catch (error) {
        solvePromise = null;
        reject(error);
      }
    });
    return solvePromise;
  }

  async function getSolution() {
    const known = getCanonicalSolution();
    if (known) return known;
    return askWorkerToSolve();
  }

  async function showHint() {
    if (finished || hintsRemaining <= 0 || solving) return;
    const requestGeneration = solveGeneration;
    playSound("button");
    solving = true;
    render();
    tipText.textContent = "Looking for a winning continuation…";
    try {
      const solution = await getSolution();
      if (requestGeneration !== solveGeneration) return;
      if (!solution || solution.length === 0) {
        showToast("No winning continuation was found from this board.", true);
        tipText.textContent = "No winning path from this position. Undo or restart to try again.";
        return;
      }
      hintsRemaining -= 1;
      hintedMove = solution[0];
      selected = solution[0].source;
      const { source, destination } = solution[0];
      tipText.textContent = `Try ${positionLabel(source)} → ${positionLabel(destination)}.`;
      playSound("hint");
      render();
    } catch (error) {
      if (requestGeneration !== solveGeneration) return;
      console.error("Could not calculate a hint.", error);
      showToast("The solver could not finish this position. Try undo or restart.", true);
      tipText.textContent = "The solver ran out of time. Your hint is still available.";
    } finally {
      if (requestGeneration === solveGeneration) solving = false;
      render();
    }
  }

  async function toggleSolutionPlayback() {
    if (playbackTimer !== null) {
      stopPlayback();
      tipText.textContent = "Solution playback stopped. The board remains at this position.";
      render();
      return;
    }
    if (finished || solving) return;

    const requestGeneration = solveGeneration;
    const savedState = new Set(state);
    solving = true;
    render();
    tipText.textContent = "Finding a winning line…";
    try {
      const solution = await getSolution();
      if (requestGeneration !== solveGeneration) return;
      if (!solution || solution.length === 0) {
        showToast("There is no winning solution from this position.", true);
        tipText.textContent = "No winning continuation is available.";
        return;
      }
      if (stateKey(savedState) !== stateKey(state)) return;
      playbackQueue = solution.slice();
      solving = false;
      playNextSolutionMove();
    } catch (error) {
      if (requestGeneration !== solveGeneration) return;
      console.error("Could not calculate a complete solution.", error);
      showToast("The solver could not finish this position.", true);
      tipText.textContent = "Try undoing a move or restarting the board.";
    } finally {
      if (requestGeneration === solveGeneration) solving = false;
      render();
    }
  }

  function playNextSolutionMove() {
    if (playbackQueue.length === 0 || finished) {
      stopPlayback();
      return;
    }
    playbackTimer = window.setTimeout(() => {
      playbackTimer = null;
      const move = playbackQueue.shift();
      if (move && state.has(move.source) && state.has(move.jumped) && !state.has(move.destination)) {
        performMove(move);
        if (!finished && playbackQueue.length > 0) playNextSolutionMove();
      } else {
        stopPlayback();
        showToast("Solution playback stopped because the board changed.", true);
      }
    }, 520);
    render();
  }

  function stopPlayback() {
    if (playbackTimer !== null) window.clearTimeout(playbackTimer);
    playbackTimer = null;
    playbackQueue = [];
  }

  function finishGame() {
    if (finished) return;
    elapsedSeconds += (performance.now() - startedAt) / 1000;
    startedAt = performance.now();
    finished = true;
    selected = null;
    hintedMove = null;
    stopPlayback();
    const won = state.size === 1;
    const stars = won ? (moveCount <= 31 ? 3 : moveCount <= 34 ? 2 : moveCount <= 40 ? 1 : 0) : 0;
    tipText.textContent = won ? "Beautifully played. You cleared the board." : `No moves remain. ${state.size} marbles are still on the board.`;
    boardStateLabel.textContent = won ? "TRIAL COMPLETE" : "NO MOVES REMAIN";
    if (won) {
      playSound("victory");
      updateBestScore();
    } else {
      playSound("failure");
    }
    render();
    showResult(won, stars);
  }

  function showResult(won, stars) {
    removeResult();
    const overlay = document.createElement("div");
    overlay.className = "result-overlay";
    overlay.id = "result-overlay";
    const starDisplay = "★".repeat(stars) + "☆".repeat(3 - stars);
    overlay.innerHTML = `
      <section class="result-card${won ? "" : " failure"}" role="dialog" aria-modal="true" aria-labelledby="result-title">
        ${won ? confettiMarkup() : ""}
        <div class="result-emoji" aria-hidden="true">${won ? "🏆" : "🧩"}</div>
        <p class="result-eyebrow">${won ? "A MASTERFUL FINISH" : "EVERY BOARD TEACHES"}
        </p>
        <h2 id="result-title">${won ? "Marble by marble." : "No moves left."}</h2>
        <p class="result-copy">${won
          ? state.has(24) ? "One marble remains, right in the heart of the board." : "One marble remains. A lovely way to clear the board."
          : `${state.size} marbles remain. Undo a move to find a new path, or begin again.`}</p>
        ${won ? `<div class="result-stars" aria-label="${stars} out of 3 stars">${starDisplay}</div>` : ""}
        <div class="result-stats">
          <div class="result-stat"><b>${moveCount}</b><small>MOVES</small></div>
          <div class="result-stat"><b>${formatTime(elapsedSeconds + (performance.now() - startedAt) / 1000)}</b><small>TIME</small></div>
          ${won ? `<div class="result-stat"><b>${stars} / 3</b><small>STARS</small></div>` : ""}
        </div>
        <div class="result-actions">
          ${won ? `<button class="result-secondary" id="result-close" type="button">Admire the board</button>` : `<button class="result-secondary" id="result-undo" type="button"${history.length ? "" : " disabled"}>Undo last move</button>`}
          <button class="result-primary" id="result-restart" type="button">${won ? "Play again" : "Try again"}</button>
        </div>
      </section>`;
    document.body.append(overlay);
    if (won) scatterConfetti(overlay.querySelector(".result-card"));
    overlay.querySelector("#result-restart").addEventListener("click", restartGame);
    overlay.querySelector("#result-close")?.addEventListener("click", removeResult);
    overlay.querySelector("#result-undo")?.addEventListener("click", () => {
      removeResult();
      undoMove();
    });
    overlay.addEventListener("click", (event) => {
      if (event.target === overlay) overlay.querySelector("#result-close")?.click();
    });
    overlay.querySelector("#result-restart")?.focus();
  }

  function confettiMarkup() {
    return Array.from({ length: 18 }, () => '<i class="confetti"></i>').join("");
  }

  function scatterConfetti(container) {
    const colors = ["#ffd166", "#63e6a5", "#21b9e8", "#35d6b1", "#f3f5f7"];
    container.querySelectorAll(".confetti").forEach((particle) => {
      particle.style.left = `${Math.random() * 100}%`;
      particle.style.backgroundColor = colors[Math.floor(Math.random() * colors.length)];
      particle.style.animationDelay = `${Math.random() * .8}s`;
      particle.style.transform = `rotate(${Math.random() * 160}deg)`;
    });
  }

  function removeResult() {
    document.querySelector("#result-overlay")?.remove();
  }

  function updateBestScore() {
    const score = { moves: moveCount, seconds: Math.round(elapsedSeconds + (performance.now() - startedAt) / 1000) };
    if (!sessionBest || score.moves < sessionBest.moves
      || score.moves === sessionBest.moves && score.seconds < sessionBest.seconds) {
      sessionBest = score;
      try {
        localStorage.setItem(BEST_KEY, JSON.stringify(sessionBest));
      } catch (error) {
        console.warn("Could not save your best result.", error);
      }
    }
    renderBestScore();
  }

  function renderBestScore() {
    const text = document.querySelector("#best-score-text");
    if (!sessionBest || !Number.isInteger(sessionBest.moves) || !Number.isFinite(sessionBest.seconds)) {
      text.textContent = "No finish yet — your first one counts.";
      return;
    }
    text.textContent = `${sessionBest.moves} moves · ${formatTime(sessionBest.seconds)}`;
  }

  function saveGame() {
    const payload = {
      occupied: [...state],
      history,
      moveCount,
      hintsRemaining,
      elapsedSeconds: Math.floor(elapsedSeconds + (finished ? 0 : (performance.now() - startedAt) / 1000)),
      finished,
    };
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(payload));
    } catch (error) {
      console.warn("Could not save your current board.", error);
    }
  }

  function loadGame() {
    const saved = safeRead(STORAGE_KEY, null);
    if (!saved || !Array.isArray(saved.occupied)) return;
    const validState = saved.occupied.every((position) => VALID_SET.has(position));
    const validHistory = Array.isArray(saved.history) && saved.history.every((item) =>
      item && Array.isArray(item.state)
      && item.state.every((position) => VALID_SET.has(position))
      && Number.isInteger(item.moveCount) && item.moveCount >= 0);
    if (!validState || !validHistory
      || !Number.isInteger(saved.moveCount) || saved.moveCount < 0
      || !Number.isInteger(saved.hintsRemaining) || saved.hintsRemaining < 0 || saved.hintsRemaining > HINT_LIMIT
      || !Number.isFinite(saved.elapsedSeconds) || saved.elapsedSeconds < 0
      || new Set(saved.occupied).size !== saved.occupied.length) {
      console.warn("Saved board data was invalid; starting a fresh board.");
      try {
        localStorage.removeItem(STORAGE_KEY);
      } catch (error) {
        console.warn("Could not clear the invalid saved board.", error);
      }
      return;
    }
    state = new Set(saved.occupied);
    history = saved.history.slice(-100);
    moveCount = saved.moveCount;
    hintsRemaining = saved.hintsRemaining;
    elapsedSeconds = saved.elapsedSeconds;
    startedAt = performance.now();
    finished = saved.finished === true;
  }

  function updateTimer() {
    if (finished) return;
    const seconds = elapsedSeconds + (performance.now() - startedAt) / 1000;
    const wholeSeconds = Math.floor(seconds);
    if (wholeSeconds !== lastTimerDisplay) {
      lastTimerDisplay = wholeSeconds;
      timerElement.textContent = formatTime(seconds);
      saveGame();
    }
    window.requestAnimationFrame(updateTimer);
  }

  function formatTime(value) {
    const seconds = Math.max(0, Math.floor(value));
    return `${String(Math.floor(seconds / 60)).padStart(2, "0")}:${String(seconds % 60).padStart(2, "0")}`;
  }

  function showToast(message, error = false) {
    window.clearTimeout(toastTimer);
    toastElement.textContent = message;
    toastElement.classList.toggle("error", error);
    toastElement.classList.add("show");
    toastTimer = window.setTimeout(() => toastElement.classList.remove("show"), 2800);
  }

  function playSound(type) {
    if (muted) return;
    try {
      const AudioContextClass = window.AudioContext || window.webkitAudioContext;
      if (!AudioContextClass) return;
      if (!audioContext) audioContext = new AudioContextClass();
      if (audioContext.state === "suspended") audioContext.resume();
      const presets = {
        select: [[660, .045, "sine"]],
        move: [[220, .06, "sine"], [330, .07, "sine"]],
        hint: [[523, .07, "sine"], [659, .09, "sine"]],
        button: [[420, .035, "sine"]],
        error: [[190, .08, "triangle"], [155, .09, "triangle"]],
        failure: [[220, .13, "sine"], [174, .18, "sine"]],
        victory: [[523, .12, "sine"], [659, .12, "sine"], [784, .12, "sine"], [1047, .27, "sine"]],
      };
      let start = audioContext.currentTime;
      for (const [frequency, duration, waveform] of presets[type] || []) {
        const oscillator = audioContext.createOscillator();
        const gain = audioContext.createGain();
        oscillator.type = waveform;
        oscillator.frequency.value = frequency;
        gain.gain.setValueAtTime(.0001, start);
        gain.gain.exponentialRampToValueAtTime(type === "victory" ? .07 : .035, start + .012);
        gain.gain.exponentialRampToValueAtTime(.0001, start + duration);
        oscillator.connect(gain);
        gain.connect(audioContext.destination);
        oscillator.start(start);
        oscillator.stop(start + duration + .015);
        start += type === "victory" ? .11 : .04;
      }
    } catch (error) {
      console.warn("Audio feedback is unavailable.", error);
    }
  }

  function openRules() {
    modal.hidden = false;
    document.querySelector("#modal-close").focus();
  }

  function closeRules() {
    modal.hidden = true;
    document.querySelector("#rules-open").focus();
  }

  document.querySelector("#modal-close").addEventListener("click", closeRules);
  document.querySelector("#modal-play").addEventListener("click", closeRules);
  document.querySelector("#rules-open").addEventListener("click", openRules);
  document.querySelector("#rules-footer").addEventListener("click", openRules);
  modal.addEventListener("click", (event) => {
    if (event.target === modal) closeRules();
  });
  document.addEventListener("keydown", (event) => {
    if (!modal.hidden) {
      if (event.key === "Escape") closeRules();
      return;
    }
    if (document.querySelector("#result-overlay")) {
      if (event.key === "Escape") removeResult();
      else if (event.key.toLowerCase() === "r" || event.key === "Enter") restartGame();
      return;
    }
    if (event.altKey || event.ctrlKey || event.metaKey) return;
    if (event.key === "Escape" && document.querySelector("#result-overlay")) {
      removeResult();
      return;
    }
    if (event.target instanceof HTMLElement
      && (event.target.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(event.target.tagName))) return;
    const key = event.key.toLowerCase();
    if (key === "h") showHint();
    else if (key === "u") undoMove();
    else if (key === "r") restartGame();
    else if (key === "s") toggleSolutionPlayback();
  });

  hintButton.addEventListener("click", showHint);
  undoButton.addEventListener("click", undoMove);
  restartButton.addEventListener("click", restartGame);
  solutionButton.addEventListener("click", toggleSolutionPlayback);
  soundToggle.classList.toggle("is-muted", muted);
  soundToggle.setAttribute("aria-label", muted ? "Enable sounds" : "Mute sounds");
  soundToggle.addEventListener("click", () => {
    muted = !muted;
    soundToggle.classList.toggle("is-muted", muted);
    soundToggle.setAttribute("aria-label", muted ? "Enable sounds" : "Mute sounds");
    try {
      localStorage.setItem("marble-masters.web.muted.v1", JSON.stringify(muted));
    } catch (error) {
      console.warn("Could not save the sound setting.", error);
    }
    if (!muted) playSound("button");
  });

  buildBoard();
  loadGame();
  render();
  renderBestScore();
  if (finished) {
    boardStateLabel.textContent = state.size === 1 ? "TRIAL COMPLETE" : "NO MOVES REMAIN";
    showResult(state.size === 1, state.size === 1
      ? moveCount <= 31 ? 3 : moveCount <= 34 ? 2 : moveCount <= 40 ? 1 : 0
      : 0);
  } else if (legalMoves(state).length === 0) {
    finishGame();
  } else {
    updateTimer();
  }
})();
