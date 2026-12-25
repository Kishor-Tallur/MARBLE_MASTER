"use strict";

const SIZE = 7;
const DIRECTIONS = [[-1, 0], [1, 0], [0, -1], [0, 1]];

let cancelled = false;

function postInterrupted(reason, metrics) {
  self.postMessage({
    completed: false,
    solutionFound: false,
    limitReached: reason,
    ...metrics,
  });
}

self.onmessage = ({ data }) => {
  if (data.command === "cancel") {
    cancelled = true;
    return;
  }
  cancelled = false;

  const startTime = performance.now();
  const timeoutMs = Number.isFinite(data.timeoutMs) ? data.timeoutMs : 12000;
  const maxVisited = Number.isInteger(data.nodeLimit) ? data.nodeLimit : 900000;
  const target = data.target === undefined || data.target === null ? null : Number(data.target);
  const VALID = data.valid || [];
  if (target !== null && !VALID.includes(target)) {
    self.postMessage({
      completed: false,
      solutionFound: false,
      limitReached: "invalid_target",
      explored: 0,
      memoHits: 0,
      failedStates: 0,
      durationSeconds: 0,
    });
    return;
  }
  const INDEX = new Map(VALID.map((position, index) => [position, index]));
  const MOVES = [];
  for (const source of VALID) {
    const row = Math.floor(source / SIZE);
    const col = source % SIZE;
    for (const [dr, dc] of DIRECTIONS) {
      const jumped = (row + dr) * SIZE + col + dc;
      const destination = (row + 2 * dr) * SIZE + col + 2 * dc;
      if (INDEX.has(jumped) && INDEX.has(destination)) {
        MOVES.push({
          source: INDEX.get(source),
          jumped: INDEX.get(jumped),
          destination: INDEX.get(destination),
          sourcePosition: source,
          jumpedPosition: jumped,
          destinationPosition: destination,
        });
      }
    }
  }
  const BITS = Array.from({ length: VALID.length }, (_, index) => 1n << BigInt(index));
  let mask = 0n;
  for (const position of data.occupied || []) {
    const index = INDEX.get(position);
    if (index !== undefined) mask |= BITS[index];
  }

  const memo = new Map();
  const path = [];
  let explored = 0;
  let memoHits = 0;
  let failedStates = 0;
  let limitReached = null;

  function metrics() {
    return {
      explored,
      memoHits,
      failedStates,
      durationSeconds: (performance.now() - startTime) / 1000,
    };
  }

  function dfs(state, marbleCount) {
    if (cancelled) {
      limitReached = "cancelled";
      return null;
    }
    if (performance.now() - startTime >= timeoutMs) {
      limitReached = "timeout";
      return null;
    }
    if (explored >= maxVisited) {
      limitReached = "node_limit";
      return null;
    }
    if (marbleCount === 1) {
      if (target === null) {
        setMemo(state, 1, []);
        return [];
      }
      if (!INDEX.has(target)) return null;
      const targetBit = 1n << BigInt(INDEX.get(target));
      if ((state & targetBit) !== 0n) {
        setMemo(state, 1, []);
        return [];
      }
      return null;
    }

    const remembered = getMemo(state, marbleCount);
    if (remembered !== undefined) {
      memoHits += 1;
      return remembered === null ? null : remembered.map((move) => move);
    }
    explored += 1;

    const candidates = [];
    for (const move of MOVES) {
      const sourceBit = BITS[move.source];
      const jumpedBit = BITS[move.jumped];
      const destinationBit = BITS[move.destination];
      if ((state & sourceBit) !== 0n
        && (state & jumpedBit) !== 0n
        && (state & destinationBit) === 0n) {
        const nextState = (state ^ sourceBit ^ jumpedBit) | destinationBit;
        candidates.push({ move, nextState });
      }
    }
    if (target !== null) {
      const targetRow = Math.floor(target / SIZE);
      const targetCol = target % SIZE;
      candidates.sort((a, b) => {
        const ar = Math.floor(a.move.destinationPosition / SIZE);
        const ac = a.move.destinationPosition % SIZE;
        const br = Math.floor(b.move.destinationPosition / SIZE);
        const bc = b.move.destinationPosition % SIZE;
        return (Math.abs(ar - targetRow) + Math.abs(ac - targetCol))
          - (Math.abs(br - targetRow) + Math.abs(bc - targetCol));
      });
    }
    for (const { move, nextState } of candidates) {
        path.push(move);
        const onward = dfs(nextState, marbleCount - 1);
        if (limitReached !== null) return null;
        if (onward !== null) {
          const result = [move, ...onward];
          setMemo(state, marbleCount, result);
          return result;
        }
        path.pop();
    }
    setMemo(state, marbleCount, null);
    failedStates += 1;
    return null;
  }

  function getMemo(state, marbleCount) {
    const countMemo = memo.get(marbleCount);
    return countMemo ? countMemo.get(state) : undefined;
  }

  function setMemo(state, marbleCount, value) {
    let countMemo = memo.get(marbleCount);
    if (!countMemo) {
      countMemo = new Map();
      memo.set(marbleCount, countMemo);
    }
    countMemo.set(state, value);
  }

  try {
    const solution = dfs(mask, (data.occupied || []).length);
    if (limitReached !== null) {
      postInterrupted(limitReached, metrics());
      return;
    }
    if (solution !== null) {
      self.postMessage({
        completed: true,
        solutionFound: true,
        limitReached: null,
        solution: solution.map((move) => ({
          source: move.sourcePosition,
          jumped: move.jumpedPosition,
          destination: move.destinationPosition,
        })),
        ...metrics(),
      });
    } else {
      self.postMessage({
        completed: true,
        solutionFound: false,
        limitReached: null,
        solution: null,
        ...metrics(),
      });
    }
  } catch (error) {
    self.postMessage({
      completed: false,
      solutionFound: false,
      limitReached: "error",
      error: error instanceof Error ? error.message : "The puzzle search failed.",
      ...metrics(),
    });
  }
};
