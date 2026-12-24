const assert = require("node:assert/strict");
const test = require("node:test");
const { summarizeUsage } = require("../.agents/skills/integration/dashboard/app.js");

const id = "aaaaaaaa-0000-4000-8000-000000000001";
const parent = { thread: id, tokens: 1000, costUsd: 0.008, threadStatus: "running" };
const duplicate = { id: id.toUpperCase(), tokens: 1000, costUsd: 0.0001, status: "completed" };

test("conflicting prices from an inactive duplicate are excluded in either order", () => {
  const other = { thread: "other", tokens: 200, costUsd: 0.002, agents: [duplicate, duplicate] };
  for (const rows of [[parent, other], [other, parent]]) {
    assert.deepEqual(summarizeUsage(rows),
      { sum: 1200, known: 2, missing: 0, cost: 0.002, partial: true });
  }
  assert.equal(summarizeUsage([{ ...parent, agents: [duplicate] }]).cost, null);
});

test("matching duplicates count once and sub-cent estimates sum before rounding", () => {
  const other = { thread: "other", tokens: 1000, costUsd: 0.008,
    agents: [{ ...duplicate, costUsd: parent.costUsd }] };
  assert.deepEqual(summarizeUsage([parent, other]),
    { sum: 2000, known: 2, missing: 0, cost: 0.016, partial: false });
});

test("a later token total supersedes earlier prices even if the new price is missing", () => {
  const latest = { thread: id, tokens: 2000 };
  for (const rows of [[parent, latest], [latest, parent]]) {
    assert.deepEqual(summarizeUsage(rows),
      { sum: 2000, known: 1, missing: 0, cost: null, partial: false });
  }
});
