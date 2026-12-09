import { expect, test } from "@playwright/test";

test("creates an estimate, shows history, and compares two records", async ({
  page,
  request,
}) => {
  const label = `E2E ${Date.now()}`;
  const apiBase = process.env.ESTIMATOR_API_URL ?? "http://127.0.0.1:8001";
  const sampleHouse = {
    square_footage: 2100,
    bedrooms: 4,
    bathrooms: 2.5,
    year_built: 2005,
    lot_size: 9200,
    distance_to_city_center: 7.3,
    school_rating: 8.5,
  };

  // Make the comparison test independent of pre-existing global history.
  const seed = await request.post(`${apiBase}/api/v1/estimates`, {
    data: { label: `${label} B`, house: sampleHouse },
  });
  expect(seed.ok()).toBeTruthy();

  await page.goto("/estimator");
  await expect(page.getByRole("heading", { name: "Property details" })).toBeVisible();

  await page.getByRole("button", { name: "Fill example" }).click();
  await page.locator("#label").fill(label);
  await page.getByRole("button", { name: "Estimate value" }).click();

  await expect(page.getByText("Estimated property value")).toBeVisible({
    timeout: 20_000,
  });
  await expect(page.getByText(label, { exact: false }).first()).toBeVisible();

  await page.goto("/estimator/history");
  await expect(page.getByText(label, { exact: true })).toBeVisible();

  const checkboxes = page.getByRole("checkbox");
  await expect(checkboxes.first()).toBeVisible();
  await checkboxes.nth(0).check();
  await checkboxes.nth(1).check();

  const compareButton = page.getByRole("link", { name: "Compare selected" });
  await expect(compareButton).toBeVisible();
  await compareButton.click();

  await expect(page.getByRole("heading", { name: "Compare two estimates" })).toBeVisible();
  await expect(page.getByRole("table")).toBeVisible();
  await expect(page.getByText("Predicted value", { exact: true }).first()).toBeVisible();
});

test("shows client-side validation errors", async ({ page }) => {
  await page.goto("/estimator");
  await page.locator("#square_footage").fill("");
  await page.getByRole("button", { name: "Estimate value" }).click();
  await expect(page.getByText("Square footage must be a number")).toBeVisible();
});

test("portal navigation reaches the market dashboard", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("link", { name: "Market Analysis" }).first().click();
  await expect(
    page.getByRole("heading", { name: "Property Market Analysis" }),
  ).toBeVisible();
  await expect(page.getByText("Market filters")).toBeVisible();
});
