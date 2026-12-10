"use strict";

const $ = (id) => document.getElementById(id);
const SESSION_KEY = "trilha-vagas-aplicacoes-v1";

// Exemplo real do catálogo simulado descartado pelos filtros do agente.
const FILTRADA_EXEMPLO = {
  empresa: "Casa Codigo Labs",
  titulo: "Analista de Suporte Técnico Júnior",
  local: "Rio de Janeiro/RJ",
  modalidade: "presencial",
  salario_brl: 2800,
  motivo: "suporte fora do alvo + presencial fora de SP/remoto",
};

const ESTADO_PILL = {
  em_triagem: "tri",
  enviada: "tri",
  teste: "teste",
  entrevista: "ent",
  aguardando: "wait",
  recusada: "end",
};

let DATA = null;
let apps = []; // [{vaga_id, empresa, titulo, score, estado, rotulo, nova}]

function esc(s) {
  return String(s == null ? "" : s)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function money(v) {
  if (v == null) return "salário não anunciado";
  return "R$ " + Number(v).toLocaleString("pt-BR") + "/mês";
}

function contratoLabel(c) {
  return { clt: "CLT", pj: "PJ", estagio: "estágio" }[c] || c;
}

function modalidadeLabel(m) {
  return { remoto: "remoto", hibrido: "híbrido", presencial: "presencial" }[m] || m;
}

function publicadaLabel(d) {
  if (d === 0) return "publicada hoje";
  if (d === 1) return "publicada ontem";
  return "publicada há " + d + " dias";
}

function hashId(id) {
  const m = String(id).match(/(\d+)\s*$/);
  if (m) return parseInt(m[1], 10);
  let h = 0;
  for (const ch of String(id)) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  return h;
}

function persist() {
  try {
    const mine = apps.filter((a) => a.minha).map((a) => ({
      vaga_id: a.vaga_id, empresa: a.empresa, titulo: a.titulo,
      score: a.score, estado: a.estado, rotulo: a.rotulo,
    }));
    sessionStorage.setItem(SESSION_KEY, JSON.stringify(mine));
  } catch (e) { /* sessão sem storage: segue em memória */ }
}

function restoreSession() {
  try {
    const raw = sessionStorage.getItem(SESSION_KEY);
    if (!raw) return [];
    const list = JSON.parse(raw);
    return Array.isArray(list) ? list.map((a) => ({ ...a, minha: true })) : [];
  } catch (e) { return []; }
}

function appliedIds() {
  return new Set(apps.map((a) => a.vaga_id));
}

function availableFeed() {
  const done = appliedIds();
  return DATA.feed.filter((j) => !done.has(j.id));
}

function fatoresHtml(job, max) {
  const items = (job.fatores || []).slice(0, max)
    .map((f) => "<li>" + esc(f.texto) + "</li>").join("");
  return '<div class="why"><b>Por que essa vaga pra você:</b><ul>' + items + "</ul></div>";
}

function metaHtml(job) {
  const sal = job.salario_brl == null
    ? "salário não anunciado"
    : "<b>" + money(job.salario_brl) + "</b>";
  return esc(job.local) + " · " + modalidadeLabel(job.modalidade) + " · " +
    contratoLabel(job.contrato) + " · " + sal + " · " + publicadaLabel(job.publicada_dias_atras);
}

function renderCounters() {
  const c = DATA.contadores;
  $("counters").innerHTML =
    "<div><b>" + c.analisadas + "</b>analisadas</div>" +
    "<div><b>" + c.filtradas + "</b>filtradas</div>" +
    "<div><b>" + c.recomendadas + "</b>recomendadas</div>" +
    '<div><b id="sentCount">' + apps.length + "</b>já enviadas</div>";
}

function renderFilters() {
  const p = DATA.perfil;
  const fam = { desenvolvimento: "Desenvolvimento", ia: "IA", dados: "Dados", sistemas: "Sistemas", qa: "QA", devops: "DevOps" };
  const chips = [
    "<b>Tech:</b> " + p.familias_alvo.map((f) => fam[f] || f).join(" · "),
    "<b>Local:</b> São Paulo ou remoto",
    "<b>Piso:</b> estágio/CLT R$ " + p.pretensao.clt.toLocaleString("pt-BR"),
    "<b>Piso PJ:</b> R$ " + p.pretensao.pj.toLocaleString("pt-BR"),
    "<b>Nível:</b> estágio e júnior",
    "<b>Fora do alvo:</b> suporte",
  ];
  $("filters").innerHTML = chips.map((c) => '<span class="chip">' + c + "</span>").join("");
}

function renderBest(appliedJob) {
  const best = appliedJob || availableFeed()[0];
  const el = $("bestCard");
  if (!best) {
    el.innerHTML =
      '<div class="frame-bar"><i></i><i></i><i></i> Agente · hoje</div>' +
      '<div class="sheet"><div class="lbl">Agente</div>' +
      "<h3>Você já se candidatou a todas as recomendadas.</h3>" +
      '<div class="meta">O agente continua monitorando novas vagas para você.</div></div>';
    return;
  }
  const sent = appliedIds().has(best.id);
  el.innerHTML =
    '<div class="frame-bar"><i></i><i></i><i></i> Melhor vaga do dia · selecionada pelo agente</div>' +
    '<div class="sheet">' +
      '<div class="lbl">Aderência ao seu perfil</div>' +
      '<div class="big">' + best.score + "<small>% de aderência</small></div>" +
      "<h3>" + esc(best.titulo) + " — " + esc(best.empresa) + "</h3>" +
      '<div class="meta">' + metaHtml(best) + "</div>" +
      fatoresHtml(best, 4) +
    "</div>" +
    '<div class="apply-row"><button class="btn' + (sent ? " sent" : "") + '" data-apply="' + best.id + '"' + (sent ? " disabled" : "") + ">" +
    (sent ? "Enviada ✓" : 'Candidatar-se agora <span aria-hidden="true">→</span>') + "</button></div>";
  bindApply(el);
}

function renderFeed() {
  const rest = availableFeed().slice(1);
  $("feedGrid").innerHTML = rest.map((job) =>
    '<article class="card">' +
      '<div class="sc">' + job.score + " <small>aderência</small></div>" +
      "<h3>" + esc(job.titulo) + " — " + esc(job.empresa) + "</h3>" +
      '<div class="meta">' + metaHtml(job) + "</div>" +
      fatoresHtml(job, 3) +
      '<div class="skills">' + job.skills.map((s) => "<span>" + esc(s) + "</span>").join("") + "</div>" +
      '<button class="btn" data-apply="' + job.id + '">Candidatar-se <span aria-hidden="true">→</span></button>' +
    "</article>"
  ).join("");
  bindApply($("feedGrid"));
}

function renderFiltered() {
  const f = FILTRADA_EXEMPLO;
  const c = DATA.contadores;
  $("filteredExample").innerHTML =
    '<div><span class="tag">Filtrada pelo agente</span><br><b>' + esc(f.empresa) + " — " + esc(f.titulo) +
    "</b> · " + esc(f.local) + " · " + modalidadeLabel(f.modalidade) + " · " + money(f.salario_brl) + "</div>" +
    "<div>Motivo: " + esc(f.motivo) + " · +" + (c.filtradas - 1) + " descartadas hoje</div>";
}

function renderApps() {
  $("appsCount").textContent = "· " + apps.length + " no total";
  $("apps").innerHTML = apps.map((a) =>
    '<div class="app' + (a.nova ? " new" : "") + '">' +
      "<div><b>" + esc(a.empresa) + "</b><small>" + esc(a.titulo) + " · aderência " + a.score + "%</small></div>" +
      '<span class="st ' + (ESTADO_PILL[a.estado] || "wait") + '">' + esc(a.rotulo) + "</span>" +
    "</div>"
  ).join("");
  renderNextSteps();
  const sc = $("sentCount");
  if (sc) sc.textContent = apps.length;
}

function renderNextSteps() {
  const steps = [];
  for (const a of apps) {
    if (a.estado === "teste") steps.push("<b>" + esc(a.empresa) + ":</b> teste técnico liberado — sua vez (o agente não responde testes por você)");
    else if (a.estado === "entrevista") steps.push("<b>" + esc(a.empresa) + ":</b> entrevista agendada — prepare-se");
    else if (a.estado === "em_triagem") steps.push("<b>" + esc(a.empresa) + ":</b> em triagem · o agente avisa quando responderem");
  }
  $("nextSteps").innerHTML = steps.length
    ? steps.slice(0, 5).map((s) => "<li>" + s + "</li>").join("")
    : '<li class="empty">Nada pendente agora. Clique em uma vaga e o agente cuida do resto.</li>';
}

function toast(msg) {
  const t = $("toast");
  t.textContent = msg;
  t.classList.add("show");
  setTimeout(() => t.classList.remove("show"), 3200);
}

function scheduleEvolution(app) {
  setTimeout(() => {
    if (hashId(app.vaga_id) % 3 === 0) {
      app.estado = "teste";
      app.rotulo = "Teste técnico liberado — sua vez";
      toast(app.empresa + ": teste técnico liberado — sua vez");
    } else {
      app.estado = "aguardando";
      app.rotulo = "Aguardando retorno";
    }
    app.nova = false;
    persist();
    renderApps();
  }, 4000);
}

function applyTo(job, btn) {
  if (!job || appliedIds().has(job.id)) return;
  btn.disabled = true;
  btn.classList.add("preparing");
  btn.innerHTML = '<span class="spin"></span>Preparando…';

  setTimeout(() => {
    btn.classList.remove("preparing");
    btn.classList.add("sent");
    btn.innerHTML = "Enviada ✓";

    const app = {
      vaga_id: job.id, empresa: job.empresa, titulo: job.titulo,
      score: job.score, estado: "em_triagem", rotulo: "Em triagem",
      minha: true, nova: true,
    };
    apps.unshift(app);
    persist();
    renderApps();
    toast("Candidatura enviada para " + job.empresa + " — o agente acompanha daqui");
    scheduleEvolution(app);
  }, 1100);
}

function bindApply(root) {
  root.querySelectorAll("[data-apply]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const job = DATA.feed.find((j) => j.id === btn.getAttribute("data-apply"));
      applyTo(job, btn);
    });
  });
}

async function init() {
  try {
    const res = await fetch("data/feed.json");
    DATA = await res.json();
  } catch (e) {
    $("headline").textContent = "Não consegui carregar as vagas.";
    return;
  }

  const c = DATA.contadores;
  $("headline").innerHTML = "Suas próximas vagas<br>já foram <em>encontradas.</em>";
  $("subline").innerHTML = "O agente leu <b>" + c.analisadas + " vagas</b> hoje, descartou " + c.filtradas +
    " que não combinam com o seu perfil e guardou aqui as <b>" + c.recomendadas +
    " que merecem o seu clique</b> — cada uma com o motivo da recomendação. Você só clica em candidatar-se.";
  $("agentStatus").innerHTML = '<span class="dot"></span>Agente ativo · <b>' + c.analisadas +
    " vagas analisadas hoje</b> · " + c.recomendadas + " combinam com você";

  apps = DATA.candidaturas.map((a) => ({
    vaga_id: a.vaga_id, empresa: a.empresa, titulo: a.titulo,
    score: a.score, estado: a.estado, rotulo: a.estado_rotulo, minha: false,
  }));
  const sessionApps = restoreSession().filter((a) => !appliedIds().has(a.vaga_id));
  apps = sessionApps.concat(apps);
  sessionApps.forEach((a) => { if (a.estado === "em_triagem") scheduleEvolution(a); });

  renderCounters();
  renderFilters();
  renderBest(null);
  renderFeed();
  renderFiltered();
  renderApps();

  const m = DATA.modelo && DATA.modelo.metricas_teste;
  const metrics = m
    ? " · benchmark simulado: AUC " + m.auc.toFixed(2).replace(".", ",") +
      " · F1 " + m.f1.toFixed(2).replace(".", ",") + " (score é apoio de priorização)"
    : "";
  $("honesty").innerHTML =
    "<b>Demonstração com vagas simuladas da categoria tech</b> · empresas e valores fictícios · " +
    "o agente prepara, você decide" + metrics;
}

document.addEventListener("DOMContentLoaded", init);
