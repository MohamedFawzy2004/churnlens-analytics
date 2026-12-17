// Capture the README screenshots of the dashboard (developer tool, not part of the analysis).
//
// Usage:  node tools/capture_screenshots.mjs
// Needs Node 22+ and Chrome, Chromium or Edge (set CHROME_PATH to override).
//
// The script starts a headless browser with its built-in screen capture, opens demo/index.html from disk
// (no server, no network), sets the viewport, opens a view the way a reader would, and saves
// the visible viewport as PNG in docs/screenshots/. The images are real renders; nothing is edited.
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, rmSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { delimiter, dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const PAGE = join(ROOT, "demo", "index.html");
const OUT = join(ROOT, "docs", "screenshots");

// Name, theme, page, width, height and device scale factor.
const VIEWS = [
  ["overview-desktop","dark","overview",1440,960,1],
  ["mobile","dark","overview",390,844,1],
  ["churn-analytics","light","patterns",1440,1024,1],
  ["silent-churn","dark","silent",1440,1080,1],
  ["model-performance","dark","model",1440,1000,1],
  ["retention-simulator","light","simulator",1440,1030,1],
  ["theme-light","light","overview",1366,860,1],
  ["theme-dark","dark","simulator",1366,1000,1],
  ["segment-explorer","dark","segments",1440,1020,1],
  ["compare","dark","compare",1440,970,1],
  ["method","light","method",1366,1000,1],
  ["mobile-compare","light","compare",390,844,1],
  ["mobile-segments","dark","segments",360,800,1],
];

const CANDIDATES = [
  process.env.CHROME_PATH,
  ...[process.env.ProgramFiles,process.env["ProgramFiles(x86)"]].filter(Boolean).flatMap(root => [
    join(root,"Google","Chrome","Application","chrome.exe"),
    join(root,"Microsoft","Edge","Application","msedge.exe"),
  ]),
  ...(process.env.PATH??"").split(delimiter).filter(Boolean).flatMap(root =>
    ["google-chrome","chromium","chromium-browser","chrome.exe","msedge.exe"].map(name => join(root,name)),
  ),
].filter(Boolean);

const browser = CANDIDATES.find(p => existsSync(p));
if (!browser) throw new Error("Set CHROME_PATH to a Chromium-based browser.");
mkdirSync(OUT, { recursive: true });
const profile = mkdtempSync(join(tmpdir(), "cl-capture-"));
try {
  for (const [name, theme, view, width, height, scale] of VIEWS.slice(0,Number(process.env.SHOT_COUNT)||VIEWS.length)) {
    const output = join(OUT, name + ".png");
    // Desktop Chromium can clamp narrow window widths. A borderless frame fixes the actual CSS viewport.
    const wrapper = join(profile, 'viewport.html');
    const pageUrl = pathToFileURL(PAGE).href+"?theme="+theme+"#"+view;
    writeFileSync(wrapper, '<!doctype html><style>body{margin:0}iframe{border:0;display:block}</style>'+
      '<iframe width="'+width+'" height="'+height+'" src="'+pageUrl+'"></iframe>');
    const run = spawnSync(browser, ["--headless=new","--hide-scrollbars","--disable-gpu","--disable-sync",
      "--disable-background-networking","--no-first-run","--no-default-browser-check","--disable-component-update",
      "--disable-extensions","--user-data-dir="+profile,"--force-device-scale-factor="+scale,
      "--virtual-time-budget=850","--window-size="+width+","+height,"--screenshot="+output,
      (width<600?pathToFileURL(wrapper).href:pageUrl)],{windowsHide:true, timeout:25000});
    if(run.status!==0) throw new Error(name+" failed. "+(run.error||run.status)+" "+run.stderr?.toString().slice(-240));
    const png = readFileSync(output);
    if(png.readUInt32BE(16)!==width*scale || png.readUInt32BE(20)!==height*scale)
      throw new Error("Unexpected dimensions for "+name);
    console.log(name, width, height, theme);
  }
} finally {
  try {rmSync(profile, {recursive:true,force:true,maxRetries:2});} catch { /* locked profile */ }
}
