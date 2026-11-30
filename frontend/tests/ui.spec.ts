import {test,expect} from "@playwright/test";
import type {Page} from "@playwright/test";

const snapshot = async(page:Page,name:string)=>{
  if(process.env.CAPTURE_SCREENSHOTS==="1")
    await page.screenshot({path:`../docs/screenshots/${name}.png`,fullPage:true,animations:"disabled"});
};

test.beforeEach(async({page})=>{
  await page.route("https://tile.openstreetmap.org/**",route=>route.abort());
});

test("demo, visual states, viewport widths and themes",async({page})=>{
  const errors:string[]=[];
  page.on("pageerror",error=>errors.push(error.message));
  await page.setViewportSize({width:1440,height:1000});
  await page.goto("/");
  await expect(page.getByRole("heading",{level:1})).toContainText("Плануйте доставку");
  await snapshot(page,"01-landing");
  await page.getByRole("link",{name:/Відкрити демонстрацію/}).click();
  await expect(page.getByRole("button",{name:"Рекомендований"})).toBeVisible();
  await snapshot(page,"05-planner");
  await page.getByRole("button",{name:/Альтернатива 1/}).click();
  await expect(page.getByRole("button",{name:/Альтернатива 1/})).toHaveAttribute("aria-pressed","true");
  await snapshot(page,"07-alternatives");
  await page.getByRole("button",{name:"Критерії",exact:true}).click();
  await expect(page.getByRole("slider",{name:"Час руху"})).toBeVisible();
  await snapshot(page,"06-criteria");
  await page.getByLabel("Навчальний сценарій").selectOption("region");
  await expect(page.getByRole("button",{name:"Рекомендований"})).toBeVisible();
  await snapshot(page,"08-regional-route");
  await page.getByRole("button",{name:"Увімкнути темну тему"}).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme","dark");
  await snapshot(page,"09-dark-theme");
  for(const width of [360,390,768,1024,1440,1920]){
    await page.setViewportSize({width,height:900});
    await expect(page.getByRole("heading",{level:1})).toBeVisible();
    expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
  }
  await page.setViewportSize({width:390,height:844});
  await page.getByRole("button",{name:"Карта",exact:true}).click();
  await expect(page.getByLabel("Навчальна схема маршрутів")).toBeVisible();
  await snapshot(page,"12-mobile");
  await page.getByRole("button",{name:"Меню",exact:true}).click();
  await page.getByRole("link",{name:"Аналітика"}).click();
  await expect(page.getByRole("heading",{name:"Аналітика маршрутів"})).toBeVisible();
  await expect(page.getByText("Динаміка розрахунків")).toBeVisible();
  expect(errors).toEqual([]);
});

test("register, plan, save, open, export and logout", async({page})=>{
  await page.setViewportSize({width:1440,height:1000});
  await page.goto("/#/login");await snapshot(page,"02-login");
  await page.getByRole("link",{name:"Створити обліковий запис"}).click();await snapshot(page,"03-registration");
  await page.getByLabel("Ім’я").fill("Волонтер QA");
  await page.getByLabel("Електронна пошта").fill("playwright@example.test");
  await page.getByLabel("Пароль").fill("playwright-local-test-pass");
  await page.getByRole("button",{name:"Зареєструватися"}).click();
  await expect(page.getByRole("heading",{name:"Планувальник маршрутів"})).toBeVisible();
  async function point(index:number, name:string, lat:string, lon:string){
    if(index===1)await page.getByRole("button",{name:"Додати зупинку"}).click();
    else await page.getByRole("button",{name:index===0?/Початок Укажіть адресу/:/Фініш Укажіть адресу/}).click();
    await page.getByLabel("Назва",{exact:true}).fill(name);
    await page.getByLabel("Широта",{exact:true}).fill(lat);
    await page.getByLabel("Довгота",{exact:true}).fill(lon);
    await page.getByRole("button",{name:"Застосувати"}).click();
  }
  await point(0,"Вокзал","48.4657","34.9858");
  await point(1,"Музей","48.4498","35.0457");
  await point(2,"Південний вокзал","48.4244","35.0769");
  await page.getByRole("button",{name:"Побудувати маршрут"}).click();
  await expect(page.getByRole("button",{name:"Рекомендований"})).toBeVisible();
  await snapshot(page,"04-multi-stop-result");
  await page.getByRole("button",{name:"Зберегти",exact:true}).click();
  await page.getByRole("dialog").getByLabel("Назва").fill("QA Дніпро");
  await page.getByRole("dialog").getByRole("button",{name:"Зберегти"}).click();
  await expect(page.getByText("Збережено у вашому кабінеті.")).toBeVisible();
  await page.getByRole("link",{name:"Збережені"}).click();
  await expect(page.getByRole("button",{name:"QA Дніпро"})).toBeVisible();
  await page.getByRole("link",{name:"Історія"}).click();
  await expect(page.getByRole("button",{name:/Вокзал → Південний вокзал/})).toBeVisible();
  await snapshot(page,"10-history");
  await page.getByRole("link",{name:"Аналітика"}).click();
  await expect(page.getByText("Побудовані маршрути")).toBeVisible();
  await expect(page.locator(".metric").first().locator("strong")).toHaveText("1");
  await snapshot(page,"11-analytics");
  await page.getByRole("link",{name:"Збережені"}).click();
  await page.getByRole("button",{name:"QA Дніпро"}).click();
  await expect(page.getByRole("button",{name:"Рекомендований"})).toBeVisible();
  await page.getByRole("button",{name:"Експорт"}).click();
  const downloading=page.waitForEvent("download");
  await page.getByRole("button",{name:"JSON",exact:true}).click();
  expect((await downloading).suggestedFilename()).toBe("volunteer-route.json");
  await page.getByRole("button",{name:"Вийти",exact:true}).click();
  await expect(page.getByRole("heading",{level:1})).toContainText("Плануйте доставку");
});
