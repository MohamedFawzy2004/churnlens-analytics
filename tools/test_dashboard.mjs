// Offline browser regression tests. Node 22+, Chrome or Edge, optional CHROME_PATH.
import { spawn } from "node:child_process";
import { existsSync, writeFileSync, readFileSync, readdirSync, mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const PAGE = join(ROOT, "demo", "index.html");
const CANDIDATES = [
  process.env.CHROME_PATH,
  ...[process.env.ProgramFiles, process.env["ProgramFiles(x86)"]].filter(Boolean).flatMap(dir => [
    join(dir, "Google", "Chrome", "Application", "chrome.exe"),
    join(dir, "Microsoft", "Edge", "Application", "msedge.exe"),
  ]),
  "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser",
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
].filter(Boolean);

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function main() {
  const browser = CANDIDATES.find((p) => existsSync(p));
  if (!browser) throw new Error("No Chrome, Chromium or Edge found. Set CHROME_PATH.");
  if (!existsSync(PAGE)) throw new Error("demo/index.html is missing: run python tools/build_demo.py first.");


  const profile = mkdtempSync(join(tmpdir(), "churnlens-tests-"));
  let port;
  const proc = spawn(browser, ["--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
    "--no-default-browser-check", "--disable-extensions", `--user-data-dir=${profile}`,
    `--remote-debugging-port=0`, "about:blank"], { stdio: "ignore" });
  try {
    let target;
    for (let i = 0; i < 50 && !target; i++) {
      await sleep(200);
      try {
        port = Number(readFileSync(join(profile, "DevToolsActivePort"), "utf8").split("\n")[0]);
        const list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
        target = list.find((t) => t.type === "page");
      } catch { /* browser still starting */ }
    }
    if (!target) throw new Error("Could not connect to the browser's DevTools endpoint.");

    const ws = new WebSocket(target.webSocketDebuggerUrl);
    await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
    let id = 0;
    const errors = [];
    const pending = new Map();
    ws.onmessage = (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.method === "Runtime.exceptionThrown" ||
          (msg.method === "Runtime.consoleAPICalled" && ["error","warning"].includes(msg.params.type)) ||
          (msg.method === "Network.requestWillBeSent" && !/^(file:|blob:|data:)/.test(msg.params.request.url)))
        errors.push(msg.method);
      if (msg.id && pending.has(msg.id)) {
        const { res, rej } = pending.get(msg.id);
        pending.delete(msg.id);
        if (msg.error) rej(new Error(msg.error.message)); else res(msg.result);
      }
    };
    const send = (method, params = {}) => new Promise((res, rej) => {
      id += 1;
      pending.set(id, { res, rej });
      ws.send(JSON.stringify({ id, method, params }));
    });
    const js = async expression => {
      const r = await send("Runtime.evaluate", {expression, awaitPromise:true, returnByValue:true});
      if (r.exceptionDetails) throw Error(expression+" "+r.exceptionDetails.exception.description);
      return r.result.value;
    };
    const check = async expr => {
      if (!await js(expr)) throw Error("Failed at "+await js("location.hash+' '+innerWidth")+": "+expr);
    };
    const click = selector => js("document.querySelector("+JSON.stringify(selector)+").click()");
    const action = name => click('[data-act="'+name+'"]');
    const key = async (key, modifiers=0) => {
      const codes = {Escape:27, Tab:9, k:75, Enter:13, ArrowLeft:37, ArrowRight:39, ArrowDown:40};
      for (const type of ["keyDown","keyUp"])
        await send("Input.dispatchKeyEvent",{type,key,modifiers,windowsVirtualKeyCode:codes[key],
          text:key==="Enter" && type==="keyDown" ? "\r" : ""});
      await sleep(45);
    };
    const size = (width,height) => send("Emulation.setDeviceMetricsOverride",{width,height,deviceScaleFactor:1,mobile:width<600});
    const route = async id => {
      await click('#side a[href="#'+id+'"]');
      await sleep(35);
      await check('location.hash==="#'+id+'" && document.querySelector("#side [aria-current]").hash===location.hash');
    };
    for (const domain of ["Page","Network","Runtime"]) await send(domain+".enable");
    await send("Browser.setDownloadBehavior",{behavior:"allow",downloadPath:profile});
    await send("Emulation.setEmulatedMedia",{features:[{name:"prefers-reduced-motion",value:"reduce"}]});
    await size(1366,768);
    await send("Page.navigate",{url:pathToFileURL(PAGE).href});
    await sleep(500);
    await check('loadError.hidden && main.innerText.includes("295")');
    await action("theme");
    if(process.argv.includes("--preview")) {
      const shot=await send("Page.captureScreenshot",{format:"png"});
      writeFileSync(join(ROOT,"private","overview-1366.png"),Buffer.from(shot.data,"base64"));
    }
    const theme = await js("document.documentElement.dataset.theme");
    await send("Page.reload");
    await sleep(350);
    await check('document.documentElement.dataset.theme==="'+theme+'"');
    await action("nav");
    await check('document.body.classList.contains("narrow")');
    await action("nav");
    await js('document.querySelector("[data-act=search]").focus()');
    await key("k",2);
    await check("popup.open && document.activeElement.id==='query'");
    await key("Escape");
    await check("!popup.open && document.activeElement.dataset.act==='search'");
    await action("help");
    await check("popup.open");
    await key("Escape");
    await route("patterns");
    await js("history.back()");
    await sleep(120);
    await check("main.innerText.includes('295')");
    await js("history.forward()");
    await sleep(120);
    await check("location.hash==='#patterns' && !!document.querySelector('.barbtn')");
    await key("k",2);
    await send("Input.insertText",{text:"confusion"});
    await key("ArrowDown");
    await check("document.activeElement.dataset.act==='go/model'");
    await key("Enter");
    await check("location.hash==='#model' && !popup.open");
    await route("patterns");
    await js('document.querySelector(".barbtn").focus()');
    await key("Tab");
    await check('document.activeElement.matches(".barbtn") && document.activeElement.querySelector(".tooltip").offsetHeight>0 && getComputedStyle(document.activeElement.querySelector(".column")).transitionDuration==="0s"');
    await key("Escape");
    await check('![...document.querySelectorAll(".tooltip")].some(t=>t.offsetHeight)');
    await key("Enter");
    await check('popup.open && popup.querySelector(".point-detail strong").textContent===popup.querySelectorAll("tbody tr")[1].cells[3].textContent');
    await key("Escape");
    await check('document.activeElement.dataset.point==="1"');
    const data = await js('JSON.parse(document.querySelector("#payload").textContent)');
    const reference = data.capacity;
    for (const name of ["dimension","den","budget"]) {
      if(name==="den") await route("silent");
      if(name==="budget") await route("simulator");
      const selector = 'input[name='+name+']';
      const count = await js('document.querySelectorAll("'+selector+'").length');
      if(count!==(name==="den"?2:3)) throw Error(name+" count "+count);
      for(let i=0;i<count;i++){
        await js('document.querySelectorAll("'+selector+'")['+i+'].click()');
        await check('document.querySelectorAll("'+selector+'")['+i+'].checked');
        if (name==="budget") {
          const row = reference[i];
          const counts = await js('[...document.querySelectorAll("#card-result .item b")].map(e=>Number(e.textContent))');
          const expected = [row.found_no_complaint, row.found-row.found_no_complaint, data.split.test_churners-row.found];
          if (counts.join()!==expected.join()) throw Error("Incorrect simulator breakdown at "+row.share+"%");
          await check('document.querySelector("#card-capacity [aria-current]").dataset.act==="budget/'+i+'"');
        }
      }
    }
    await route("segments");
    for(const [index,group] of data.heat.entries()) {
      await action("heat/"+index);
      const left = index%4, right = left+4;
      await check('document.querySelector("[name=a]").value==="'+left+'" && document.querySelector("[name=b]").value==="'+right+'"');
      const difference = await js('document.getElementById("card-difference").innerText');
      const rate = j => data.heat[j].churned/data.heat[j].customers;
      if (!difference.includes((100*(rate(right)-rate(left))).toFixed(1)+" pp") ||
          (group.customers<30 && !difference.includes("Small sample"))) throw Error("Segment discrepancy "+index);
    }
    await action("heat/3");
    await check('document.querySelector("[name=a]").value==="3"');
    await action("reset");
    await route("model");
    await js('document.querySelector(".skip").focus()');
    await key("Enter");
    await check('location.hash==="#model" && document.activeElement===main');
    await js('window.matrixStatus=document.querySelector("#card-conf [aria-live]");true');
    for(const cell of ["tn","tp","fn","fp"]){
      await js('document.querySelector(\'[data-act="cell/'+cell+'"]\').focus()');
      await key("Enter");
      await check('matrixStatus.isConnected && document.activeElement.dataset.act==="cell/'+cell+'"');
      await check('document.querySelectorAll(".matrix [aria-pressed=true]").length===1');
      const counts = data.errors_by_complaint[cell.toUpperCase()];
      const detail = await js('document.querySelector("#card-conf [aria-live]").innerText');
      if(!detail.includes(counts["No complaint"]+" without a recorded complaint and "+counts.Complaint+" with one"))
        throw Error("Unexpected complaint breakdown "+cell);
      await check('document.querySelector(\'[data-act="cell/'+cell+'"]\').getAttribute("aria-pressed")==="true"');
    }
    await route("compare");
    for(const [lo,hi] of [[0,1],[0,2],[1,2]]) {
      for (const [name,value] of [["low",lo],["high",hi]])
        await js('(()=>{const s=document.querySelector("[name='+name+']");if ([...s.options].find(o=>+o.value==='+value+').disabled) throw Error("Disabled option");s.value='+value+';s.dispatchEvent(new Event("change",{bubbles:true}))})()');
      await check('document.querySelector("[name=low]").value==='+lo+'+"" && document.querySelector("[name=high]").value==='+hi+'+""');
      const a = reference[lo], b = reference[hi];
      const result = await js('main.innerText');
      const extra = b.k - a.k;
      const hits = b.found - a.found;
      const detail = await js('document.getElementById("card-increment").innerText');
      if (!detail.includes(hits+" of "+extra) || !detail.includes((100*hits/extra).toFixed(1)+"%"))
        throw Error("Incorrect additional review results");
      for (const field of ["k", "found", "found_no_complaint"]) {
        if(!result.includes("+"+(b[field]-a[field]))) throw Error("Incorrect "+field);
      }
      for (const field of ["precision","recall"]) {
        const delta = (100*(b[field]-a[field])).toFixed(1);
        if(!result.includes(delta+" pp")) throw Error("Incorrect "+field);
      }
    }
    await check('main.innerText.includes("+63") && main.innerText.includes("+21")');
    await action("copy");
    await sleep(150);
    await check('popup.querySelector("textarea")?.value.length>0 || toast.innerText.includes("Copied")');
    await key("Escape");
    // Force the clipboard-denied branch only on this disposable profile.
    await js('Object.defineProperty(navigator,"clipboard",{value:undefined,configurable:true});true');
    await action("copy");
    await check('popup.open && popup.querySelector("textarea").value.includes("21")');
    await key("Escape");
    await js("delete navigator.clipboard");
    await action("export");
    for(const ext of ["csv","svg"]) {
      await click('dialog [data-act^="'+ext+'/"]');
      let file;
      for(let i=0;i<30&&!file;i++){
        await sleep(80);
        file=readdirSync(profile).find(f=>f.endsWith("."+ext));
      }
      if(!file) throw Error("Missing download "+ext);
      if(file!=="ChurnLens-diff-10-20."+ext) throw Error("Unexpected comparison download "+file);
      const content=readFileSync(join(profile,file),"utf8");
      if(/NaN|undefined|<script/i.test(content) || !(ext==="csv"?content.includes("63")&&content.includes("21"):content.includes("</svg>"))) throw Error(file);
      if(ext==="svg") await check("new DOMParser().parseFromString("+JSON.stringify(content)+", 'image/svg+xml').documentElement.localName==='svg'");
      if (process.argv.includes("--preview"))
        writeFileSync(join(ROOT,"private","dashboard-export."+ext),content);
      console.log(file,"validated");
    }
    await key("Escape");
    await action("present");
    await check("document.body.classList.contains('present')");
    await key("ArrowRight");
    await check("location.hash==='#method' && document.body.classList.contains('present')");
    await key("ArrowLeft");
    await check("location.hash==='#compare'");
    await key("Escape");
    await check("!document.body.classList.contains('present')");
    // Offline references must round-trip without revealing the local file path.
    const share = async hash => {
      await action("share");
      await check('popup.open && popup.querySelector("textarea").value==='+JSON.stringify(hash));
      await key("Escape");
    };
    const deepLink = async hash => {
      await send("Page.navigate",{url:pathToFileURL(PAGE).href+hash});
      await sleep(120);
      await check('location.hash==='+JSON.stringify(hash));
    };
    await share("#compare?from=10&to=20");
    await deepLink("#compare?from=5&to=10");
    await share("#compare?from=5&to=10");
    await check('document.querySelector("[name=low]").value==="0" && document.querySelector("[name=high]").value==="1"');
    await deepLink("#compare?from=20&to=5");
    await share("#compare?from=5&to=10");
    await action("reset");
    await check('location.hash==="#compare?from=10&to=20"');
    await deepLink("#simulator?budget=5");
    await check('document.querySelector("[name=budget]:checked").value==="0"');
    await action("budget/2");
    await check('location.hash==="#simulator?budget=20"');
    await share("#simulator?budget=20");
    await send("Page.reload");
    await sleep(400);
    await check('document.querySelector("[name=budget]:checked").value==="2"');
    await deepLink("#simulator?budget=99");
    await share("#simulator?budget=20");
    await route("patterns");
    for(const prefix of ["expand","table"]){
      await click('[data-act^="'+prefix+'/"]');
      await check("popup.open && !!popup.querySelector('table')");
      await key("Escape");
    }
    await size(360,800);
    await sleep(150);
    await action("nav");
    await check('document.body.classList.contains("drawer")');
    await key("Escape");
    await check('document.activeElement.dataset.act==="nav"');
    // The last two widths exercise reflow at the CSS equivalents of 200% and 400% zoom.
    const sizes=[[1920,1080],[1536,864],[1440,900],[1366,768],[1280,720],[1024,768],[768,1024],[430,932],[390,844],[375,812],[360,800],[683,384],[320,200]];
    for(const [w,h] of sizes) {
      await size(w,h);
      for(let i=0;i<2;i++){
        await action("theme");
        for(const id of ["overview","patterns","silent","segments","model","simulator","compare","method"]){
          if(await js("side.inert")) await action("nav");
          await route(id);
          const tree=await send("Accessibility.getFullAXTree");
          const unnamed=tree.nodes.filter(n=>!n.ignored && ["button","link","combobox","radio"].includes(n.role.value) && !n.name?.value);
          if(unnamed.length) throw Error(id+" unnamed controls "+unnamed.length);
          await check('innerWidth==='+w+' && innerHeight==='+h+' && document.documentElement.scrollWidth<=innerWidth && loadError.hidden && !/NaN|undefined/.test(main.innerText)');
          await check('[...document.querySelectorAll("button,a[href]")].every(b=>b.innerText.trim()||b.ariaLabel||b.title)');
          await check('[...main.querySelectorAll("button,select,.tabs label")].every(b=>!b.offsetHeight||(b.offsetWidth>=24&&b.offsetHeight>=24))');
          await check('[...main.querySelectorAll(".scroll")].every(el=>el.scrollWidth<=el.clientWidth||el.tabIndex===0)');
          // A page with no horizontal scrollbar can still clip text inside its controls.
          await check(`[...main.querySelectorAll("button, .tabs span, h1, h2, h3, p, small")].every(el=>{
            if (!el.clientWidth) return true;
            const style=getComputedStyle(el);
            return (!["hidden","clip"].includes(style.overflowX) || el.scrollWidth<=el.clientWidth+1)
              && (!["hidden","clip"].includes(style.overflowY) || el.scrollHeight<=el.clientHeight+1);
          })`);
        }
      }
      console.log(w,h,"both themes passed");
    }
    await size(1366,768);
    await send("Emulation.setEmulatedMedia",{features:[{name:"forced-colors",value:"active"}]});
    await route("patterns");
    await check('matchMedia("(forced-colors: active)").matches && getComputedStyle(document.querySelector(".column")).backgroundColor!==getComputedStyle(document.querySelector("#main .card")).backgroundColor');
    await check('getComputedStyle(document.querySelector(".tabs input:checked+span")).textDecorationLine.includes("underline")');
    await send("Emulation.setEmulatedMedia",{media:"print"});
    await check("paper.offsetHeight>0 && !main.offsetHeight");
    await check('paper.innerText.includes("295 of 495") && paper.querySelectorAll("tbody tr").length===3 && paper.scrollWidth<=paper.clientWidth');
    const pdf=await send("Page.printToPDF",{printBackground:true});
    if(pdf.data.length<1000) throw Error("Empty print");
    if (process.argv.includes("--preview"))
      writeFileSync(join(ROOT,"private","dashboard-preview.pdf"),Buffer.from(pdf.data,"base64"));
    if(errors.length) throw Error(errors.join(","));
    console.log("Interactions, print and offline checks passed");
    ws.close();
  } finally {
    proc.kill();
    await sleep(500);
    try { rmSync(profile,{recursive:true,force:true,maxRetries:2}); } catch {console.warn("Browser profile locked");}
  }
}
main().catch(err=>{console.error(err);process.exitCode=1});


