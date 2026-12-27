const assert = require("node:assert/strict");
const test = require("node:test");
const { activityGroups } = require("../.agents/skills/integration/dashboard/app.js");

test("counts distinct sessions before filtering and prefers the registered parent", () => {
  const owner = { id: "a", thread: "parent", threadStatus: "running", agents: [
    { id: "CHILD", status: "running" }, { id: "/root/check", status: "completed" }
  ] };
  const feature = { id: "b", thread: "child", threadStatus: "idle", agents: [
    { id: "/root/check", status: "running" }
  ] };
  for (const scope of [[owner, feature], [feature, owner]]) {
    for (const showAll of [false, true]) {
      const { groups, count, total } = activityGroups(scope, showAll);
      assert.equal(count, 2);
      assert.equal(total, 4);
      assert.equal(groups.filter(g => g.showParent).length, showAll ? 2 : 1);
      assert.deepEqual(groups.flatMap(g => g.children).map(a => a.id),
        showAll ? ["/root/check", "/root/check"] : ["/root/check"]);
    }
  }
});

test("duplicate rows and child sessions count once across boards", () => {
  const first = { id: "a", thread: "owner", threadStatus: "running", agents: [{ id: "agent", status: "running" }] };
  const second = { ...first, id: "b", thread: "OWNER", agents: [{ id: "AGENT", status: "running" }] };
  const { count, total, groups } = activityGroups([first, second], true);
  assert.equal(count, 2);
  assert.equal(total, 2);
  assert.equal(groups.length, 1);
  assert.equal(groups[0].children.length, 1);
});

test("manual activity stays visible without counting empty placeholders", () => {
  const blank = { id: "plan", thread: "" };
  assert.deepEqual(activityGroups([blank], true), { groups: [], count: 0, total: 0 });
  const manual = { id: "external", threadStatus: "running" };
  const { count, total, groups } = activityGroups([blank, manual], false);
  assert.equal(count, 1);
  assert.equal(total, 1);
  assert.equal(groups[0].id, manual.id);
});
