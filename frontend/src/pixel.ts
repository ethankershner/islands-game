// The old-computer sea chart look: a sepia palette, ordered dithering and hand-placed
// pixel sprites. Sprites are character grids (one character per pixel), so they live in
// code and need no image assets. All art here is original.

export const PX = {
  parchment: "#e6cf98",
  parchmentDark: "#d6ba7e",
  parchmentLine: "#c9ab72",
  ink: "#3a2410",
  inkSoft: "#6a4a28",
  sea: "#8fada4",
  seaDeep: "#6f8f8a",
  shallow: "#b4c8b4",
  foam: "#e6dcc0",
  sand: "#e8d4a0",
  sandDark: "#cdb47c",
  grass: { flat: "#a8a468", hilly: "#999654", cliffs: "#a29f62" } as Record<string, string>,
  grassDark: "#8c8850",
  rock: "#a89878",
  rockDark: "#7e705a",
  storm: "#5e605a",
  stormLight: "#7a7c74",
  dirt: "#c8a870",
  gold: "#b8862a",
  enemy: "#8a2418",
};

/** A muted flag colour per captain that still tells rivals apart on sepia. */
export function ownerColor(id: number): string {
  const hue = (id * 137.508) % 360;
  return `hsl(${hue.toFixed(0)} 45% 40%)`;
}

/** A cheap integer hash for speckles and waves. */
export const hash = (x: number, y: number) => {
  let h = (x * 374761393 + y * 668265263) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return (h ^ (h >>> 16)) >>> 0;
};

/** 4x4 Bayer threshold in [0, 1): use `t > bayer(x, y)` to dither a mix of t. */
const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
export const bayer = (x: number, y: number) => BAYER[(y & 3) * 4 + (x & 3)] / 16;

export function hexRgb(hex: string): [number, number, number] {
  const n = parseInt(hex.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

// --- sprites ---------------------------------------------------------------------------

const COLORS: Record<string, string> = {
  o: PX.ink,
  r: "#9a3a20", // red roof
  R: "#6a4a28", // brown roof
  w: "#f0e0b8", // wall
  k: "#5a4a38", // window
  d: "#4a2c14", // door
  s: "#b8a888", // stone
  S: "#8a7a62", // dark stone
  b: "#8a5a2c", // wood
  B: "#5a3818", // dark wood
  y: "#d8b860", // grain
  Y: "#a88838",
  g: "#b8b878", // light green
  G: "#8c8850", // dark green
  t: "#6a7a40", // tree
  T: "#4a5428",
  f: PX.gold, // flag (overridable)
  c: "#f0e4c8", // cloth, sail
  m: "#6a6a60", // metal
  e: "#c8601c", // ember, spice
  x: "#e6dcc0", // smoke, foam
};

const DARK: Record<string, string> = { b: "#3a3634", B: "#1c1a19", c: "#8a8680", w: "#8a8680", r: "#3a3634", R: "#3a3634" };

const BASE: Record<string, string[]> = {
  house: ["....o....", "...oro...", "..orrro..", ".orrrrro.", "orrrrrrro", ".owwkwwo.", ".owwdwwo.", ".ooooooo."],
  house2: ["....o....", "...oRo...", "..oRRRo..", ".oRRRRRo.", "oRRRRRRRo", ".owkwwwo.", ".owwwdwo.", ".ooooooo."],
  hut: ["...ooo...", "..oRRRo..", ".oRRRRRo.", "ooooooooo", ".obbkbbo.", ".obbdbbo.", ".ooooooo."],
  stonehouse: [".....o.....", "....oSo....", "...oSSSo...", "..oSSSSSo..", ".oSSSSSSSo.", "ooooooooooo", ".oskssskso.", ".osssdssso.", ".ooooooooo."],
  longhouse: [
    "......ooo......",
    "....ooRRRoo....",
    "..ooRRRRRRRoo..",
    "ooRRRRRRRRRRRoo",
    ".owwkwwwwwkwwo.",
    ".owwwwwdwwwwwo.",
    ".owwwwwdwwwwwo.",
    ".ooooooooooooo.",
  ],
  tree: ["..ooo..", ".ottto.", "otttTto", "otTttTo", ".otTto.", "..obo..", "..obo..", "...o..."],
  pine: ["...o...", "..oto..", "..oto..", ".ottto.", ".otTto.", "ottTtto", "otTtTto", "ooooooo", "..obo..", "..ooo.."],
  logs: ["...ooo...", "..obbbo..", ".ooooooo.", "obbbobbbo", "ooooooooo"],
  rocks: ["....ooo....", "...osSso...", "..osssSsoo.", ".osSsssssSo", "osssSssSsso", "ooooooooooo"],
  mine: [
    ".....ooo.....",
    "...ooGGGoo...",
    "..oGGGGGGGo..",
    ".oGGoooooGGo.",
    "oGGobBBBboGGo",
    "oGGoBoooBoGGo",
    "oGGoBoooBoGGo",
    "ooooooooooooo",
  ],
  field: ["ooooooooooooo", "oyYyYyYyYyYyo", "oYyYyYyYyYyYo", "oyYyYyYyYyYyo", "oYyYyYyYyYyYo", "ooooooooooooo"],
  hemp: ["ooooooooooooo", "ogGgGgGgGgGgo", "oGgGgGgGgGgGo", "ogGgGgGgGgGgo", "oGgGgGgGgGgGo", "ooooooooooooo"],
  bush: [".ooo.", "oteto", "ottto", "oetTo", ".ooo."],
  net: ["o.....o", "bo.o.ob", "b.o.o.b", "bo.o.ob", "b.o.o.b", "b.....b", "b.....b", "o.....o"],
  wheel: ["..ooo..", ".omSmo.", "omSoSmo", "oSoooSo", "omSoSmo", ".omSmo.", "..ooo.."],
  chimney: [".xx..", "xxxx.", ".xxx.", "..xx.", ".ooo.", ".oSo.", ".oSo.", ".oeo.", ".oSo.", ".oSo.", ".ooo."],
  cloth: ["bbbbbbb", ".ocoRo.", ".ocoRo.", ".ocoRo.", ".ocoRo.", ".o.oRo.", "b.....b", "b.....b"],
  crate: ["ooooo", "obBbo", "oBbBo", "obBbo", "ooooo"],
  swords: ["m.....m", ".m...m.", "..m.m..", "...m...", "..m.m..", ".o...o.", "o.....o"],
  coin: ["..ooo..", ".offfo.", "offoffo", "offoffo", "offoffo", ".offfo.", "..ooo.."],
  cannon: [".ooooooo.", "ommmmmmmo", ".ooooooo.", "..obo....", "..ooo...."],
  banner: ["of...", "offf.", "offff", "offf.", "of...", "o....", "o....", "o....", "o....", "o...."],
  tower: [
    "....f....",
    "....ff...",
    "....o....",
    "..ooooo..",
    ".oRRRRRo.",
    "ooooooooo",
    ".obbbbbo.",
    "..obkbo..",
    "..obbbo..",
    "..obbbo..",
    "..obkbo..",
    "..obbbo..",
    ".obbbbbo.",
    ".obbdbbo.",
    "ooooooooo",
  ],
  fortwall: [
    "......o.o.o......",
    "......sssss......",
    "......sSsSs......",
    "o.o.o.sssss.o.o.o",
    "sssssssskssssssss",
    "sSsSsSsssssSsSsSs",
    "sssssssddssssssss",
    "sssssssddssssssss",
    "ooooooooooooooooo",
  ],
  hall: [
    "......f.....",
    ".....fff....",
    "......o.....",
    ".....ooo....",
    "....orrro...",
    "...orrrrro..",
    "..orrrrrrro.",
    ".orrrrrrrrro",
    "oooooooooooo",
    ".owkwwwwkwo.",
    ".owwwddwwwo.",
    ".owwwddwwwo.",
    ".oooooooooo.",
  ],
  scaffold: [
    "bbbbbbbbbbb",
    "b.b.....b.b",
    "bb.b...b.bb",
    "b...b.b...b",
    "bbbbbbbbbbb",
    "b...b.b...b",
    "bb.b...b.bb",
    "b.b.....b.b",
    "bbbbbbbbbbb",
  ],
  pier: ["o...............o", "ooooooooooooooooo", "obBbBbBbBbBbBbBbo", "ooooooooooooooooo", ".o...o...o...o..."],
  hull: [
    "..o..o..o..o...",
    "..b..b..b..b...",
    ".obbbbbbbbbbbo.",
    "obBbBbBbBbBbBbo",
    ".obbbbbbbbbbbo.",
    "..ooooooooooo..",
    "ooooooooooooooo",
    "BBBBBBBBBBBBBBB",
  ],
  stalls: [
    "ooooooo.ooooooo",
    "orcrcro.oRcRcRo",
    "ooooooo.ooooooo",
    ".o...o...o...o.",
    ".obbbo...obbbo.",
    ".oyeyo...ogego.",
    ".ooooo...ooooo.",
  ],
  ship: [
    "......f......",
    "......o......",
    "...occcco....",
    "...occccco...",
    "...occccco...",
    "....occcco...",
    "......o......",
    "obbbbbbbbbbbo",
    ".obbbbbbbbbo.",
    "..ooooooooo..",
  ],
  // One sprite per ship class, sized by the ship: a 9-pixel sloop to a 23-pixel ship of the line.
  sloop: [
    "....f....",
    "....o....",
    "...occo..",
    "..occco..",
    "..occco..",
    "....o....",
    "obbbbbbbo",
    ".ooooooo.",
  ],
  merchantman: [
    "....f.....f....",
    "....o.....o....",
    "..occco.occco..",
    "..occco.occco..",
    "..occco.occco..",
    "....o.....o....",
    "..oyyo..oyyo...",
    "obbbbbbbbbbbbbo",
    "obBBBBBBBBBBBbo",
    ".obbbbbbbbbbbo.",
    "..ooooooooooo..",
  ],
  settlers_barque: [
    "...f...f...f...",
    "...o...o...o...",
    "..oco.oco.oco..",
    "..oco.oco.oco..",
    "...o...o...o...",
    "..orro...orro..",
    "..owwo...owwo..",
    "obbbbbbbbbbbbbo",
    ".obbbbbbbbbbbo.",
    "..ooooooooooo..",
  ],
  brigantine: [
    "....f.....f....",
    "....o.....o....",
    "..occco.occcco.",
    "..occco.occcco.",
    "..occco.occcco.",
    "...occo..occco.",
    "....o.....o....",
    "obbbbbbbbbbbbbo",
    "obobobobobobobo",
    ".obbbbbbbbbbbo.",
    "..ooooooooooo..",
  ],
  corsair: [
    "....f....f...",
    "....o....o...",
    "...oro..oro..",
    "..orrro.orro.",
    ".orrrro.orrro",
    "....o....o...",
    "obbbbbbbbbbbo",
    ".oBoBoBoBoBo.",
    "..ooooooooo..",
  ],
  frigate: [
    "....f....f....f....",
    "....o....o....o....",
    "..occcoocccooccco..",
    "..occcoocccooccco..",
    "..occcoocccooccco..",
    "....o..occco..o....",
    "....o....o....o....",
    "obbbbbbbbbbbbbbbbbo",
    "obobobobobobobobobo",
    ".obbbbbbbbbbbbbbbo.",
    "..ooooooooooooooo..",
  ],
  bomb_ketch: [
    "..........f....",
    "..........o....",
    "........occcco.",
    "........occcco.",
    "...mm...occcco.",
    "..ommo...occco.",
    "..ommo....o....",
    "obbbbbbbbbbbbbo",
    "obBBBBBBBBBBBbo",
    ".obbbbbbbbbbbo.",
    "..ooooooooooo..",
  ],
  galleon: [
    ".....f....f....f.....",
    ".....o....o....o.....",
    "...occcoocccooccco...",
    "...occcoocccooccco...",
    "...occcoocccooccco...",
    "oooooo....o....o.....",
    "owkwoo....o....o.....",
    "oyyyyyyyyyyyyyyyyyyyo",
    "obobobobobobobobobobo",
    "obBBBBBBBBBBBBBBBBBbo",
    ".obbbbbbbbbbbbbbbbbo.",
    "..ooooooooooooooooo..",
  ],
  ship_of_the_line: [
    ".....f.....f.....f.....",
    ".....o.....o.....o.....",
    "....oco...oco...oco....",
    ".....o.....o.....o.....",
    "...occco.occco.occco...",
    "...occco.occco.occco...",
    "...occco.occco.occco...",
    ".....o.....o.....o.....",
    "obbbbbbbbbbbbbbbbbbbbbo",
    "obobobobobobobobobobobo",
    "obbbbbbbbbbbbbbbbbbbbbo",
    "obobobobobobobobobobobo",
    ".obbbbbbbbbbbbbbbbbbbo.",
    "..ooooooooooooooooooo..",
  ],
  lighthouse: [
    "..eee..",
    ".oeeeo.",
    "ooooooo",
    ".owwwo.",
    ".orrro.",
    ".owwwo.",
    ".owwwo.",
    ".orrro.",
    ".owwwo.",
    "owwwwwo",
    "orrrrro",
    "owwdwwo",
    "ooooooo",
  ],
  cloud: ["..xxx....", ".xxxxxxx.", "xxxxxxxxx", ".xxxxxxx.", "........."],
  tinyhouse: ["..o..", ".oro.", "orrro", ".owo."],
  tinyhouse2: ["..o..", ".oRo.", "oRRRo", ".owo."],
  flag: ["off.", "offf", "of..", "o...", "o...", "o..."],
  shrub: [".oo.", "otto", "oTto", ".oo."],
  hill: ["...ooooo...", "..oGGGGGo..", ".oGgGGGgGo.", "oGGGGGGGGGo"],
  jetty: ["obo", "oBo", "obo", "oBo", "obo", "oBo", "obo", "oBo", "obo", "o.o"],
};

/** Buildings are drawn from parts: [sprite, dx, dy] relative to the plot's base point. */
const PARTS: Record<string, [string, number, number][]> = {
  housing: [["house", -4, 0], ["house2", 5, 2]],
  farm: [["field", -2, 1], ["hut", 7, 0]],
  fishery: [["hut", -3, 0], ["net", 6, 1]],
  lumber_camp: [["pine", -5, 0], ["pine", 0, -2], ["logs", 5, 1]],
  quarry: [["rocks", -1, 0], ["crate", 6, 1]],
  mine: [["mine", 0, 0]],
  hemp_field: [["hemp", 0, 1]],
  resin_tapper: [["pine", -4, 0], ["pine", 4, -1], ["crate", 0, 1]],
  spice_grove: [["bush", -5, 0], ["bush", 0, -2], ["bush", 5, 1]],
  sawmill: [["hut", -3, 0], ["wheel", 6, -1], ["logs", 6, 1]],
  weavery: [["house2", -3, 0], ["cloth", 5, 0]],
  smelter: [["chimney", 4, -5], ["stonehouse", -1, 0]],
  workshop: [["house", -2, 0], ["wheel", 6, -4]],
  armory: [["stonehouse", 0, 0], ["swords", 0, -10]],
  foundry: [["chimney", 3, -5], ["stonehouse", -2, 0], ["cannon", 6, 1]],
  harbor: [["pier", 0, 0], ["crate", 4, -5]],
  shipyard: [["hull", 0, 0]],
  warehouse: [["longhouse", 0, 0], ["crate", 8, 1]],
  market: [["stalls", 0, 0]],
  counting_house: [["stonehouse", 0, 0], ["coin", 0, -10]],
  barracks: [["longhouse", 0, 0], ["banner", 7, -6]],
  fort: [["fortwall", 0, 0], ["banner", 1, -8]],
  watchtower: [["tower", 0, 0]],
  hall1: [["hall", 0, 0]],
  hall2: [["house2", -9, 1], ["house2", 9, 1], ["hall", 0, 0]],
  hall3: [["tower", -11, 1], ["tower", 11, 1], ["house2", -6, 2], ["house2", 6, 2], ["hall", 0, 0]],
  site: [["scaffold", 0, 0]],
};

export interface Sprite {
  canvas: HTMLCanvasElement;
  /** where the base point (bottom centre) sits inside the canvas */
  ax: number;
  ay: number;
}

export interface SpriteOpts {
  flag?: string;
  dark?: boolean;
  flip?: boolean;
}

const spriteCache = new Map<string, Sprite>();

function partBox(name: string, dx: number, dy: number) {
  const rows = BASE[name];
  const w = Math.max(...rows.map((r) => r.length));
  const h = rows.length;
  const x0 = dx - Math.floor(w / 2);
  return { rows, x0, y0: dy - h, x1: x0 + w, y1: dy };
}

/** A sprite, a building made of parts, or a hall level ("hall1".."hall3"). */
export function sprite(name: string, opts: SpriteOpts = {}): Sprite {
  const ck = `${name}|${opts.flag ?? ""}|${opts.dark ? 1 : 0}|${opts.flip ? 1 : 0}`;
  const hit = spriteCache.get(ck);
  if (hit) return hit;
  const parts = PARTS[name] ?? (BASE[name] ? [[name, 0, 0] as [string, number, number]] : [["house", 0, 0] as [string, number, number]]);
  const boxes = parts.map(([n, dx, dy]) => partBox(n, dx, dy));
  const x0 = Math.min(...boxes.map((b) => b.x0));
  const y0 = Math.min(...boxes.map((b) => b.y0));
  const x1 = Math.max(...boxes.map((b) => b.x1));
  const y1 = Math.max(...boxes.map((b) => b.y1));
  const canvas = document.createElement("canvas");
  canvas.width = x1 - x0;
  canvas.height = y1 - y0;
  const ctx = canvas.getContext("2d")!;
  for (const b of boxes) {
    b.rows.forEach((row, j) => {
      for (let i = 0; i < row.length; i++) {
        const ch = row[i];
        if (ch === ".") continue;
        let col = COLORS[ch] ?? PX.ink;
        if (ch === "f" && opts.flag) col = opts.flag;
        if (opts.dark && DARK[ch]) col = DARK[ch];
        ctx.fillStyle = col;
        const px = b.x0 - x0 + i;
        ctx.fillRect(opts.flip ? canvas.width - 1 - px : px, b.y0 - y0 + j, 1, 1);
      }
    });
  }
  const ax = opts.flip ? canvas.width + x0 : -x0;
  const out = { canvas, ax, ay: -y0 };
  spriteCache.set(ck, out);
  return out;
}

/** Draw a sprite with its base point at (x, y), in whatever transform ctx has. */
export function drawSprite(ctx: CanvasRenderingContext2D, name: string, x: number, y: number, opts?: SpriteOpts) {
  const s = sprite(name, opts);
  ctx.drawImage(s.canvas, Math.round(x - s.ax), Math.round(y - s.ay));
}

/** Ship classes smallest to biggest (by hull, as ships.yaml): the chart draws a fleet as its biggest. */
export const SHIP_ORDER = ["sloop", "merchantman", "settlers_barque", "brigantine", "corsair", "bomb_ketch", "frigate", "galleon", "ship_of_the_line"];

/** The sprite for a ship class ("ship" for an unknown or unseen one). */
export const shipSprite = (cls?: string | null) => (cls && cls in BASE ? cls : "ship");

/** The biggest class in a list. */
export function flagshipOf(classes: (string | undefined)[]): string | undefined {
  let best: string | undefined;
  for (const c of classes) if (c && SHIP_ORDER.indexOf(c) > SHIP_ORDER.indexOf(best ?? "")) best = c;
  return best;
}

/** Half a ship sprite's width, for placing labels and spacing fleets. */
export const shipHalfWidth = (cls?: string | null) => Math.ceil(BASE[shipSprite(cls)][0].length / 2);

export const isBuilding = (t: string) => t in PARTS;

/** Which building types sit by the water in the island scene. */
export const COASTAL = new Set(["harbor", "shipyard", "fishery"]);

export const nice = (s: string) => s.replace(/_/g, " ");
export const title = (s: string) => nice(s).replace(/\b\w/g, (c) => c.toUpperCase());
