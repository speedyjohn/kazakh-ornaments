import "@fontsource-variable/radio-canada";
import "@fontsource-variable/radio-canada-big";
import "./style.css";
import { getOrnament, getPalettes, type Felts, type Name, type Part } from "./api";
import {
  countLimits,
  fileAddress,
  fromAddress,
  randomSeed,
  shapeQuery,
  toAddress,
  withCount,
  type Order,
} from "./order";
import { RECUTS, Stage } from "./stage";

const byId = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;

const NAMED_PARTS: [Part, string, "centre" | "border" | null][] = [
  ["centre", "Medallion", "centre"],
  ["border", "Border", "border"],
  ["wave", "Frame", null],
];

const work = byId("work");
const width = byId<HTMLInputElement>("width");
const stage = new Stage(byId("stage"), (what) => change({ [what]: randomSeed() }, "push"));

let palettes: Record<string, Felts> = {};
let order: Order;
let shown: Order | null = null;
let request = new AbortController();

function change(part: Partial<Order>, history: "push" | "replace" = "replace"): void {
  const next = { ...order, ...part };
  order = withCount(next, next.count);
  window.history[`${history}State`](null, "", toAddress(order));
  render();
}

function render(): void {
  showControls();
  stage.setFelts(palettes[order.palette]!);
  stage.setTwin(order.twin);
  if (!shown || shapeQuery(shown) !== shapeQuery(order)) void grow();
}

async function grow(): Promise<void> {
  request.abort();
  request = new AbortController();
  const { signal } = request;
  const wanted = order;
  work.ariaBusy = "true";
  say("");
  try {
    const { svg, names } = await getOrnament(shapeQuery(wanted), signal);
    if (signal.aborted) return;
    const before = shown;
    const sameShape = before && shapeOnly(before) === shapeOnly(wanted);
    stage.show(svg, describe(names), wanted.layout === "pattern", (part) => {
      if (!before || !sameShape) return true;
      const what = RECUTS[part];
      return what !== undefined && before[what] !== wanted[what];
    });
    shown = wanted;
    showNames(names);
  } catch {
    if (signal.aborted) return;
    say("The ornament did not arrive.", grow);
  }
  work.ariaBusy = "false";
}

const shapeOnly = (from: Order) => shapeQuery({ ...from, centre: 0, border: 0 });

const describe = (names: Partial<Record<Part, Name>>) =>
  `Kazakh ornament: ${NAMED_PARTS.flatMap(([part, title]) => {
    const name = names[part];
    return name ? [`${title.toLowerCase()} ${name[0]}, ${name[1].toLowerCase()}`] : [];
  }).join("; ")}`;

function say(text: string, retry?: () => void): void {
  const message = byId("message");
  message.textContent = text;
  if (!retry) return;
  const again = document.createElement("button");
  again.type = "button";
  again.textContent = "Try again";
  again.addEventListener("click", retry);
  message.append(" ", again);
}

function showNames(names: Partial<Record<Part, Name>>): void {
  const focused = document.activeElement?.closest<HTMLElement>("#names button")?.dataset.what;
  byId("names").replaceChildren(
    ...NAMED_PARTS.flatMap(([part, title, what]) => {
      const name = names[part];
      if (!name) return [];
      const [kazakh, english, about] = name;
      const item = document.createElement("li");
      const heading = document.createElement("h2");
      const text = document.createElement("p");
      const place = document.createElement("span");
      place.textContent = title;
      heading.append(place, kazakh);
      text.textContent = `${english}. ${about}`;
      item.append(heading, text);
      if (what) {
        const button = document.createElement("button");
        button.type = "button";
        button.dataset.what = what;
        button.textContent = `Another ${title.toLowerCase()}`;
        button.addEventListener("click", () => change({ [what]: randomSeed() }, "push"));
        item.append(button);
      }
      return [item];
    }),
  );
  if (focused) document.querySelector<HTMLElement>(`#names [data-what="${focused}"]`)?.focus();
}

function showControls(): void {
  for (const input of document.querySelectorAll<HTMLInputElement>("input[type=radio]"))
    input.checked = input.value === String(order[input.name as keyof Order]);
  const limits = countLimits(order.layout);
  byId("counts").hidden = !limits;
  byId("counts").querySelector("legend")!.textContent = order.layout === "border" ? "Repeats" : "Medallions";
  byId("count").textContent = String(order.count);
  byId<HTMLButtonElement>("fewer").disabled = order.count === limits?.[0];
  byId<HTMLButtonElement>("more").disabled = order.count === limits?.[1];
  byId("details").hidden = order.layout === "border";
  showFiles();
}

function showFiles(): void {
  const fits = width.value !== "" && width.checkValidity();
  byId("width-error").textContent = fits ? "" : "Between 2 and 1,000 cm.";
  width.ariaInvalid = String(!fits);
  for (const [id, lines] of [
    ["save-felt", false],
    ["save-lines", true],
  ] as const) {
    const link = byId<HTMLAnchorElement>(id);
    if (fits) link.href = fileAddress(order, width.valueAsNumber, lines);
    else link.removeAttribute("href");
  }
}

function showPalettes(): void {
  byId("palettes").replaceChildren(
    ...Object.entries(palettes).map(([name, felts]) => {
      const label = document.createElement("label");
      const input = document.createElement("input");
      const swatch = document.createElement("span");
      Object.assign(input, { type: "radio", name: "palette", value: name });
      swatch.className = "swatch";
      swatch.title = name;
      input.ariaLabel = name;
      for (const felt of [felts.ground, felts.main, felts.second, felts.light]) {
        const strip = document.createElement("i");
        strip.style.background = felt;
        swatch.append(strip);
      }
      label.append(input, swatch);
      return label;
    }),
  );
}

const fresh = () => change({ centre: randomSeed(), border: randomSeed() }, "push");

document.addEventListener("change", ({ target }) => {
  if (!(target instanceof HTMLInputElement) || target.type !== "radio") return;
  change({ [target.name]: target.name === "twin" ? target.value === "true" : target.value });
});
document.addEventListener("keydown", (event) => {
  const busy = (event.target as Element).closest("button, a, input");
  if (event.code !== "Space" || busy || event.repeat || !order) return;
  event.preventDefault();
  fresh();
});
byId("controls").addEventListener("submit", (event) => event.preventDefault());
byId("fresh").addEventListener("click", fresh);
byId("fewer").addEventListener("click", () => change({ count: order.count - 1 }));
byId("more").addEventListener("click", () => change({ count: order.count + 1 }));
width.addEventListener("input", showFiles);
window.addEventListener("popstate", () => {
  order = fromAddress(location.search, Object.keys(palettes));
  render();
});

async function start(): Promise<void> {
  say("");
  try {
    palettes = await getPalettes();
  } catch {
    say("The server does not answer.", start);
    return;
  }
  showPalettes();
  order = fromAddress(location.search, Object.keys(palettes));
  document.body.classList.add("ready");
  render();
}

void start();
