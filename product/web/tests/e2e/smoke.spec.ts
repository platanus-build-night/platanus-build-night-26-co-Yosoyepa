import { expect, test, type Browser, type Page } from "@playwright/test";
import { readFileSync } from "node:fs";

const STORAGE_KEY = "cloudpath.session.v1";

function fixture<T>(name: string): T {
  return JSON.parse(
    readFileSync(
      new URL(`../../src/contracts/generated/fixtures/${name}`, import.meta.url),
      "utf8",
    ),
  ) as T;
}

const seededSession = JSON.stringify({
  schemaVersion: 1,
  profile: fixture("demo-profile.json"),
  route: fixture("demo-route.json"),
  attempts: [],
});

async function seedDemoSession(page: Page) {
  await page.addInitScript(
    ({ key, value }) => window.localStorage.setItem(key, value),
    { key: STORAGE_KEY, value: seededSession },
  );
}

async function runJudgedPath(browser: Browser, run: number) {
  const context = await browser.newContext({
    viewport: { width: 1440, height: 900 },
    reducedMotion: "reduce",
  });
  const page = await context.newPage();
  await seedDemoSession(page);

  await test.step(`recorrido determinista ${run}: ruta y lección`, async () => {
    await page.goto("/route");
    await expect(
      page.getByRole("heading", { name: "Tu ruta Cloud Practitioner" }),
    ).toBeVisible();

    await page
      .getByRole("link", { name: /Continuar con IAM/i })
      .click();
    await expect(
      page.getByRole("heading", {
        name: /Fundamentos de IAM/i,
      }),
    ).toBeVisible();
    await expect(page.getByText("Modo respaldo").first()).toBeVisible();

    await page
      .getByRole("link", { name: "Probar lo que entendí" })
      .click();
  });

  await test.step(`recorrido determinista ${run}: evaluación`, async () => {
    await expect(
      page.getByRole("heading", { name: "Decide como si fuera el examen." }),
    ).toBeVisible();
    await page
      .getByRole("radio", {
        name: "Cifrar el bucket con una clave administrada en AWS KMS",
      })
      .check();
    await page.locator('input[name="confidence"][value="high"]').check();
    await page
      .getByRole("button", { name: "Comprobar respuesta" })
      .click();
  });

  await test.step(`recorrido determinista ${run}: recalibración`, async () => {
    await expect(page.getByText("Señal provisional aplicada")).toBeVisible();
    await expect(page.getByText("-15 dominio")).toBeVisible();
    await expect(page.getByText("Modo respaldo")).toBeVisible();
    await expect(
      page.getByText(
        "IAM frente a KMS: control de acceso y cifrado no son lo mismo",
      ),
    ).toBeVisible();

    const interventionCta = page.getByRole("link", {
      name: /Iniciar práctica guiada/i,
    });
    await expect(interventionCta).toBeVisible();
    await expect(
      page.getByRole("link", { name: "What is AWS Key Management Service?" }),
    ).toBeVisible();

    await interventionCta.click();
    await expect(
      page.getByRole("heading", {
        name: /IAM frente a KMS: quién puede entrar y qué queda ilegible/i,
      }),
    ).toBeVisible();
    await expect(page.getByText("Modo respaldo").first()).toBeVisible();
    await expect(page.getByText("AWS Documentation").first()).toBeVisible();
  });

  await context.close();
}

test("el camino juzgado funciona dos veces con el respaldo local", async ({
  browser,
}) => {
  await runJudgedPath(browser, 1);
  await runJudgedPath(browser, 2);
});

test("la landing conserva CTA y ancho útil en desktop y mobile reducido", async ({
  browser,
}) => {
  for (const viewport of [
    { width: 1440, height: 900 },
    { width: 390, height: 844 },
  ]) {
    const context = await browser.newContext({
      viewport,
      reducedMotion: "reduce",
    });
    const page = await context.newPage();
    await page.goto("/");

    await expect(
      page.getByRole("heading", {
        name: /Tu error cambia el camino/i,
      }),
    ).toBeVisible();
    await expect(
      page.getByRole("link", { name: /Construir mi ruta/i }).first(),
    ).toBeVisible();
    await expect(page.locator(".ignition-track--static")).toBeVisible();

    const hasHorizontalOverflow = await page.evaluate(
      () =>
        document.documentElement.scrollWidth >
        document.documentElement.clientWidth + 1,
    );
    expect(
      hasHorizontalOverflow,
      `${viewport.width}x${viewport.height} no debe tener overflow horizontal`,
    ).toBe(false);

    await context.close();
  }
});
