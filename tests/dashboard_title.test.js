const assert = require("node:assert/strict");
const test = require("node:test");
const { dashboardBrand } = require("../.agents/skills/integration/dashboard/app.js");
const icon = "a".repeat(64) + ".svg";

test("the task name stays independent of activity, features and the owner tab", () => {
  const owner = { id: "integration", projectName: "Demo", title: "Combined integration", current: "Testing" };
  const feature = { id: "api", title: "API", taskName: "Check responses" };
  assert.deepEqual(dashboardBrand([feature, owner]), { project: "Demo", task: "Integration desk", icon: "brand.svg" });
  assert.deepEqual(dashboardBrand([feature, { ...owner, taskName: "CSV export", projectIcon: icon }]),
    { project: "Demo", task: "CSV export", icon: "/media/" + icon });
});

test("combined views show the shared project and individual views use the selected board", () => {
  const first = { owner: true, projectName: "Demo", taskName: "CSV export", groupTitle: "First" };
  const second = { owner: true, projectName: "Demo", taskName: "Search", groupTitle: "Second" };
  first.projectIcon = icon;
  assert.deepEqual(dashboardBrand([first, second]), { project: "Demo", task: "Integration desk", icon: "brand.svg" });
  second.projectIcon = icon;
  assert.equal(dashboardBrand([first, second]).icon, "/media/" + icon);
  second.projectName = "Other";
  assert.deepEqual(dashboardBrand([first, second]), { project: "Multiple projects", task: "Integration desk", icon: "brand.svg" });
  assert.deepEqual(dashboardBrand([second]), { project: "Other", task: "Search", icon: "/media/" + icon });
});

test("only local image IDs can replace Merge", () => {
  for (const projectIcon of ["https://example.invalid/logo.png", "../" + icon, "a".repeat(64) + ".mp4"]) {
    assert.equal(dashboardBrand([{ id: "integration", projectIcon }]).icon, "brand.svg");
  }
});
