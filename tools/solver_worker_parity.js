"use strict";

const fs = require("fs");
const vm = require("vm");
const { performance } = require("perf_hooks");

const [validJson, occupiedJson, targetJson] = process.argv.slice(2);
if (!validJson || !occupiedJson) {
  console.error("valid and occupied JSON arguments are required");
  process.exit(2);
}

let posted;
const sandbox = {
  self: {
    postMessage(message) {
      posted = message;
    },
  },
  performance,
  console,
};
vm.createContext(sandbox);
const workerSource = fs.readFileSync(
  require("path").join(__dirname, "..", "web", "solver-worker.js"),
  "utf8",
);
vm.runInContext(workerSource, sandbox);
sandbox.self.onmessage({
  data: {
    valid: JSON.parse(validJson),
    occupied: JSON.parse(occupiedJson),
    target: targetJson ? JSON.parse(targetJson) : undefined,
    nodeLimit: 10000000,
    timeoutMs: 60000,
  },
});
process.stdout.write(JSON.stringify(posted));
