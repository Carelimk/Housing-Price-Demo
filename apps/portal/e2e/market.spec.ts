import { expect, test } from "@playwright/test";

test("market dashboard filters, what-if, and CSV export", async ({ page, request }) => {
  await page.goto("/market");

  await expect(
    page.getByRole("heading", { name: "Property Market Analysis" }),
  ).toBeVisible();
  await expect(page.getByRole("heading", { name: "Matching properties" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Price distribution" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Property table" })).toBeVisible();

  await page.locator("#price_max").fill("300000");
  await page.getByRole("button", { name: "Apply filters" }).click();
  await expect(page).toHaveURL(/price_max=300000/);
  await expect(page.getByText(/35 matching properties/).first()).toBeVisible();

  await page.getByRole("button", { name: "Run what-if" }).click();
  await expect(page.getByText("Predicted value")).toBeVisible({ timeout: 20_000 });

  const csv = await request.get("/market/export/csv?sort=price&direction=desc&price_max=300000");
  expect(csv.ok()).toBeTruthy();
  expect(await csv.text()).toContain("square_footage");

  const pdf = await request.get("/market/export/pdf?sort=price&direction=desc");
  expect(pdf.ok()).toBeTruthy();
  expect(pdf.headers()["content-type"]).toContain("application/pdf");
});
