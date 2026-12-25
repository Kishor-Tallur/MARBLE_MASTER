"use strict";

function referenceMove(valid, occupied, move) {
  const [source, jumped, destination] = move;
  if (!Array.isArray(source) || !Array.isArray(jumped) || !Array.isArray(destination)) return false;
  if ([source, jumped, destination].some((point) =>
    point.length !== 2
    || point.some((value) => !Number.isInteger(value)))) return false;
  const key = (point) => `${point[0]},${point[1]}`;
  const validSet = new Set(valid.map(key));
  if (!validSet.has(key(source)) || !validSet.has(key(jumped)) || !validSet.has(key(destination))) return false;
  const dr = jumped[0] - source[0];
  const dc = jumped[1] - source[1];
  if (Math.abs(dr) + Math.abs(dc) !== 1) return false;
  if (destination[0] !== source[0] + 2 * dr || destination[1] !== source[1] + 2 * dc) return false;
  const occupiedSet = new Set(occupied.map(key));
  return occupiedSet.has(key(source)) && occupiedSet.has(key(jumped)) && !occupiedSet.has(key(destination));
}

const fixtures = JSON.parse(require("fs").readFileSync(process.argv[2], "utf8"));
for (const fixture of fixtures) {
  const occupied = fixture.occupied || fixture.valid;
  const actual = referenceMove(
    fixture.valid,
    occupied,
    [fixture.source, fixture.jumped, fixture.destination],
  );
  if (actual !== fixture.expected) process.exitCode = 1;
  console.log(`${fixture.name}=${actual}`);
}
