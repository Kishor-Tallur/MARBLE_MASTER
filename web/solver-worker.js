"use strict";

const SIZE = 7;
const VALID = [];
for (let row = 0; row < SIZE; row += 1) {
  for (let col = 0; col < SIZE; col += 1) {
    if (row >= 2 && row <= 4 || col >= 2 && col <= 4) VALID.push(row * SIZE + col);
  }
}
const INDEX = new Map(VALID.map((position, index) => [position, index]));
const DIRECTIONS = [[-1, 0], [1, 0], [0, -1], [0, 1]];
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

self.onmessage = ({ data }) => {
  const startTime = performance.now();
  const deadlineMs = 12000;
  const maxVisited = 900000;
  const occupied = new Set(data.occupied);
  let mask = 0n;
  for (const position of occupied) {
    const index = INDEX.get(position);
    if (index !== undefined) mask |= BITS[index];
  }

  const failed = new Set();
  const path = [];
  let visited = 0;
  const timeLimit = { expired: false };

  function dfs(state, marbleCount) {
    if (marbleCount === 1) return true;
    if (visited >= maxVisited || performance.now() - startTime >= deadlineMs) {
      timeLimit.expired = true;
      return false;
    }
    const key = state.toString();
    if (failed.has(key)) return false;
    visited += 1;

    const candidates = [];
    for (const move of MOVES) {
      const sourceBit = BITS[move.source];
      const jumpedBit = BITS[move.jumped];
      const destinationBit = BITS[move.destination];
      if ((state & sourceBit) !== 0n
        && (state & jumpedBit) !== 0n
        && (state & destinationBit) === 0n) {
        const nextState = state ^ sourceBit ^ jumpedBit | destinationBit;
        const onward = countMoves(nextState);
        candidates.push({ move, nextState, onward });
      }
    }

    candidates.sort((a, b) => a.onward - b.onward);
    for (const { move, nextState } of candidates) {
      path.push(move);
      if (dfs(nextState, marbleCount - 1)) return true;
      path.pop();
      if (timeLimit.expired) return false;
    }
    failed.add(key);
    return false;
  }

  function countMoves(state) {
    let count = 0;
    for (const move of MOVES) {
      if ((state & BITS[move.source]) !== 0n
        && (state & BITS[move.jumped]) !== 0n
        && (state & BITS[move.destination]) === 0n) count += 1;
    }
    return count;
  }

  try {
    const solved = dfs(mask, occupied.size);
    if (solved) {
      self.postMessage({
        solution: path.map((move) => ({
          source: move.sourcePosition,
          jumped: move.jumpedPosition,
          destination: move.destinationPosition,
        })),
        visited,
      });
    } else if (timeLimit.expired) {
      self.postMessage({ error: "The search reached its safe time or memory limit.", visited });
    } else {
      self.postMessage({ solution: null, visited });
    }
  } catch (error) {
    self.postMessage({ error: error instanceof Error ? error.message : "The puzzle search failed." });
  }
};
