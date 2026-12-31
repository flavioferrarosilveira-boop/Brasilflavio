#!/usr/bin/env node
/* Confere o site Brasil em Dia. Rode na raiz do repositório.
   node verificar.js                       testes, nomes repetidos e todas as abas
   node verificar.js --fotos aba pasta     fotos da aba: celular claro, celular escuro e computador */
const { spawn, spawnSync } = require("child_process"), fs = require("fs"), path = require("path"), vm = require("vm"), net = require("net");
const { chromium } = require("playwright");
const fotos = process.argv[2] === "--fotos", aba = process.argv[3], pasta = process.argv[4];
if (!fs.existsSync("index.html") || !fs.existsSync("scripts/coletar.py")) { console.error("Rode na raiz do repositório do site."); process.exit(2); }
if (fotos && !(aba && pasta)) { console.error("Uso: --fotos <aba> <pasta>"); process.exit(2); }
const portaLivre = () => new Promise(ok => { const s = net.createServer().listen(0, "127.0.0.1", () => { const p = s.address().port; s.close(() => ok(p)); }); });

(async () => {
  let ruim = 0; const mal = (...x) => { ruim++; console.log("PROBLEMA", ...x); };
  if (!fotos) {
    const t = spawnSync("python3", ["-m", "unittest", "discover", "-s", "scripts", "-p", "teste_*.py"], { encoding: "utf8" });
    if (t.status) mal("testes\n" + t.stderr.slice(-1500)); else console.log("testes:", t.stderr.trim().split("\n").filter(l => l.startsWith("Ran"))[0]);
    /* os arquivos dividem o mesmo espaço de nomes: juntos, um nome repetido vira erro */
    const arqs = [...fs.readFileSync("index.html", "utf8").matchAll(/src="(assets\/[\w-]+\.js)/g)].map(m => m[1]);
    try { new vm.Script(arqs.map(a => fs.readFileSync(a, "utf8")).join("\n")); console.log("código:", arqs.length, "arquivos sem conflito"); } catch (e) { mal("código", e.message, "(o site inteiro não abre; o resto não foi conferido)"); process.exitCode = 1; return; }
  }
  const porta = await portaLivre(), site = `http://127.0.0.1:${porta}/`;
  const srv = spawn("python3", ["-m", "http.server", String(porta), "--bind", "127.0.0.1"], { stdio: "ignore" });
  let b;
  try {
    for (let i = 0; i < 50; i++) { try { await fetch(site); break; } catch { await new Promise(r => setTimeout(r, 100)); } }
    b = await chromium.launch();
    const abre = async (p, id) => { await p.goto(`${site}?${Math.random()}#${id}`); await p.waitForFunction(() => document.querySelector("#abas .itens a") && document.querySelector("main").innerText.trim().length > 60, null, { timeout: 8000 }); await p.waitForTimeout(fotos ? 800 : 150); };
    const p0 = await b.newPage(); await abre(p0, "resumo");
    const abas = await p0.$$eval('#abas .itens a[href^="#"]', l => l.map(a => a.getAttribute("href").slice(1))); await p0.close();
    if (fotos) {
      if (!abas.includes(aba)) throw new Error(`aba "${aba}" não existe. Abas: ${abas.join(", ")}`);
      fs.mkdirSync(pasta, { recursive: true });
      await Promise.all([["celular", 390, "light"], ["celular-escuro", 390, "dark"], ["computador", 1360, "light"]].map(async ([nome, w, c]) => {
        const p = await (await b.newContext({ viewport: { width: w, height: 900 }, colorScheme: c })).newPage(); await abre(p, aba);
        await p.evaluate(async () => { for (const i of document.images) i.loading = "eager"; await Promise.all([...document.images].map(i => i.decode().catch(() => { }))); });
        const H = await p.evaluate(() => Math.ceil(document.querySelector("main").getBoundingClientRect().bottom + scrollY));
        for (let y = 0, i = 0; y < H; y += 2000, i++) { const f = path.join(pasta, `${aba}-${nome}-${i}.png`); await p.screenshot({ path: f, fullPage: true, clip: { x: 0, y, width: w, height: Math.min(2000, H - y) } }); console.log(f); }
      }));
    } else {
      let n = 0;
      for (const w of [390, 1200]) await Promise.all([0, 1, 2, 3].map(async q => {
        const p = await b.newPage({ viewport: { width: w, height: 800 } }); let id; p.on("pageerror", e => mal(w, id, e.message));
        for (let i = q; i < abas.length; i += 4) {
          id = abas[i]; n++;
          try { await abre(p, id); } catch { mal(w, id, "tela vazia"); continue; }
          const [sobra, texto] = await p.evaluate(() => [document.documentElement.scrollWidth - innerWidth, (document.querySelector("main").innerText.match(/.{0,30}(?:\bNaN\b|\bundefined\b|\[object|\bInfinity\b).{0,20}/) || [])[0]]);
          if (sobra > 0) mal(w, id, `passa ${sobra} px da largura`); if (texto) mal(w, id, texto);
        }
      }));
      console.log("telas:", n);
    }
  } finally { await b?.close(); srv.kill(); }
  console.log(ruim ? `${ruim} problema(s)` : "tudo certo"); process.exitCode = ruim ? 1 : 0;
})().catch(e => { console.error(e.message); process.exitCode = 1; });
