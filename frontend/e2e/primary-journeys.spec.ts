import { expect, test } from "@playwright/test";

test("opens the skill workspace from the landing page", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Know what to learn before you invest the time." })).toBeVisible();
  await expect(page.getByRole("link", { name: "API", exact: true })).toHaveAttribute(
    "href",
    "https://api.example.test/docs",
  );
  await page.getByRole("link", { name: /Explore skills/ }).first().click();
  await expect(page).toHaveURL(/\/dashboard\/skills/);
  await expect(page.getByRole("heading", { name: "Skill explorer" })).toBeVisible();
});

test("filters jobs by country and salary with sample context", async ({ page }) => {
  await page.goto("/dashboard/jobs?scope=all");
  await page.getByText("Location & salary").click();
  await page.getByRole("combobox", { name: "Country", exact: true }).selectOption("US");
  await expect(page).toHaveURL(/country=US/);
  await page.getByRole("combobox", { name: "Minimum", exact: true }).selectOption("100000");
  await expect(page).toHaveURL(/salary_min=100000/);
  await expect(page.getByText("United States: 2 retained postings.")).toBeVisible();
  await expect(page.locator("tbody tr").filter({ hasText: "Analytics Engineer" }).first()).toBeVisible();
});

test("moves from a skill signal to its learning evidence", async ({ page }) => {
  await page.goto("/dashboard/skills?scope=all");
  await page.getByRole("link", { name: /SQL/ }).click();
  await expect(page).toHaveURL(/\/dashboard\/skills\/SQL/);
  await expect(page.getByRole("heading", { name: "SQL", exact: true })).toBeVisible();
  await expect(page.getByText("Why this skill ranks here")).toBeVisible();
  await expect(page.getByText("Query data with SQL")).toBeVisible();
});
