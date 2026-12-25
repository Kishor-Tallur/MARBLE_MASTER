"use strict";

const fs = require("fs");
const vm = require("vm");
const path = require("path");
const { performance } = require("perf_hooks");

const geometry = [];
for (let row = 0; row < 7; row += 1) {
  for (let col = 0; col < 7; col += 1) {
    if (row >= 2 && row <= 4 || col >= 2 && col <= 4) geometry.push(row * 7 + col);
  }
}

const fixtures = [
  { id: "center-empty", occupied: geometry.filter((p) => p !== 24), target: null },
  { id: "center-target", occupied: geometry.filter((p) => p !== 24), target: 24 },
  { id: "one-marble", occupied: [24], target: null },
  { id: "impossible-pair", occupied: [14, 46], target: null },
  { id: "generated-4", occupied: [10, 18, 26, 33], target: 24 },
  { id: "generated-8", occupied: [2, 9, 10, 15, 17, 18, 26, 33], target: 24 },
  { id: "generated-12", occupied: [2, 10, 15, 16, 17, 18, 23, 24, 26, 27, 31, 32], target: 24 },
  { id: "limited-low-budget", occupied: geometry.filter((p) => p !== 24), target: 24, nodeLimit: 1000 },
];

for (const fixture of fixtures) {
  let posted;
  const sandbox = {
    self: { postMessage(message) { posted = message; } },
    performance,
    console,
  };
  vm.createContext(sandbox);
  const source = fs.readFileSync(path.join(__dirname, "..", "web", "solver-worker.js"), "utf8");
  vm.runInContext(source, sandbox);
  sandbox.self.onmessage({
    data: {
      valid: geometry,
      occupied: fixture.occupied,
      target: fixture.target,
      timeoutMs: 12000,
      nodeLimit: fixture.nodeLimit || 900000,
    },
  });
  console.log(JSON.stringify({
    id: fixture.id,
    initialMarbles: fixture.occupied.length,
    target: fixture.target,
    ...posted,
  }));
}

console.log(JSON.stringify({ id: "center-target-repeat-note", note: "Run this harness repeatedly for cold/warm observations; VM harness creates a fresh worker context per process." }));
