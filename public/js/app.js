/* Portfolio - rendu dynamique, i18n FR/EN et chatbot RAG */
"use strict";

const I18N = {
  fr: {
    "nav.about": "À propos", "nav.skills": "Compétences", "nav.projects": "Projets",
    "nav.experience": "Expérience", "nav.education": "Formation", "nav.contact": "Contact",
    "nav.cv": "Télécharger mon CV",
    "nav.cv_ready": "Télécharger mon CV (approuvé)",
    "hero.hello": "Bonjour, je suis",
    "hero.cta_projects": "Voir mes projets", "hero.cta_contact": "Me contacter",
    "hero.cta_chat": "Discuter avec mon assistant IA",
    "about.title": "À propos",
    "fact.location": "Localisation", "fact.availability": "Disponibilité", "fact.target": "Postes visés",
    "skills.title": "Compétences",
    "projects.title": "Projets", "projects.all": "Tous", "projects.more": "Voir le détail",
    "mascot.lines": ["Salut !", "Pose-moi une question sur Ahmed", "Il cherche un CDI dès février 2027", "Clique sur moi !"],
    "experience.title": "Expérience professionnelle",
    "education.title": "Formation", "education.languages": "Langues", "education.interests": "Centres d'intérêt",
    "contact.title": "Contact", "contact.subtitle": "Un poste, un stage, une collaboration ? Écrivez-moi.",
    "contact.email": "Email", "contact.phone": "Téléphone", "contact.linkedin": "LinkedIn", "contact.github": "GitHub",
    "footer.top": "Retour en haut",
    "chat.title": "Assistant IA d'Ahmed",
    "chat.status": "Propulsé par ma base de connaissances (RAG)",
    "chat.placeholder": "Posez votre question… (ex : mes projets, mon stage chez Sensoft)",
    "chat.welcome": "Bonjour ! Je suis l'assistant IA d'Ahmed. Je réponds à vos questions sur son profil, ses projets, son expérience et ses compétences à partir de sa base de connaissances. Que souhaitez-vous savoir ?",
    "chat.suggestions": ["Quels sont ses projets ?", "Parle-moi de son expérience", "Comment le contacter ?"],
    "chat.error": "Une erreur est survenue, réessayez.",
    "chat.sources": "Sources :",
    "chat.badge.llm": "LLM",
    "chat.badge.rag": "base de connaissances",
    "chat.badge.fallback": "hors base",
    "cv.title": "Télécharger mon CV",
    "cv.text": "L'accès au CV est soumis à validation. Laisse ton email professionnel : dès que la demande est approuvée, reclique sur le bouton pour télécharger le PDF.",
    "cv.email_ph": "email@entreprise.com", "cv.name_ph": "Ton nom", "cv.company_ph": "Société",
    "cv.submit": "Demander l'accès",
    "cv.sent": "Demande envoyée à Ahmed. Reclique sur le bouton CV dès approbation.",
    "cv.pending": "Demande en attente d'approbation.",
    "cv.rejected": "Demande refusée.",
    "cv.none": "Aucune demande enregistrée pour ce navigateur.",
    "cv.approved": "Accès approuvé, téléchargement du CV...",
  },
  en: {
    "nav.about": "About", "nav.skills": "Skills", "nav.projects": "Projects",
    "nav.experience": "Experience", "nav.education": "Education", "nav.contact": "Contact",
    "nav.cv": "Download my CV",
    "nav.cv_ready": "Download my CV (approved)",
    "hero.hello": "Hi, I'm",
    "hero.cta_projects": "See my projects", "hero.cta_contact": "Contact me",
    "hero.cta_chat": "Chat with my AI assistant",
    "about.title": "About",
    "fact.location": "Location", "fact.availability": "Availability", "fact.target": "Target roles",
    "skills.title": "Skills",
    "projects.title": "Projects", "projects.all": "All", "projects.more": "View details",
    "mascot.lines": ["Hi there!", "Ask me anything about Ahmed", "He's looking for a full-time role from February 2027", "Click me!"],
    "experience.title": "Professional experience",
    "education.title": "Education", "education.languages": "Languages", "education.interests": "Interests",
    "contact.title": "Contact", "contact.subtitle": "A job, an internship, a collaboration? Get in touch.",
    "contact.email": "Email", "contact.phone": "Phone", "contact.linkedin": "LinkedIn", "contact.github": "GitHub",
    "footer.top": "Back to top",
    "chat.title": "Ahmed's AI assistant",
    "chat.status": "Powered by my knowledge base (RAG)",
    "chat.placeholder": "Ask your question… (e.g. my projects, my Sensoft internship)",
    "chat.welcome": "Hello! I'm Ahmed's AI assistant. I answer questions about his profile, projects, experience and skills from his knowledge base. What would you like to know?",
    "chat.suggestions": ["What are his projects?", "Tell me about his experience", "How can I contact him?"],
    "chat.error": "Something went wrong, please try again.",
    "chat.sources": "Sources:",
    "chat.badge.llm": "LLM",
    "chat.badge.rag": "knowledge base",
    "chat.badge.fallback": "off-base",
    "cv.title": "Download my CV",
    "cv.text": "CV access requires approval. Leave your work email: once approved, click the button again to download the PDF.",
    "cv.email_ph": "email@company.com", "cv.name_ph": "Your name", "cv.company_ph": "Company",
    "cv.submit": "Request access",
    "cv.sent": "Request sent to Ahmed. Click the CV button again once approved.",
    "cv.pending": "Request pending approval.",
    "cv.rejected": "Request denied.",
    "cv.none": "No request registered for this browser.",
    "cv.approved": "Access approved, downloading CV...",
  }
};

const state = {
  lang: (navigator.language || "fr").toLowerCase().startsWith("fr") ? "fr" : "en",
  profile: null,
  projects: [],
  experience: [],
  activeFilter: "all"
};

const $ = (sel) => document.querySelector(sel);
const t = (key) => (I18N[state.lang] && I18N[state.lang][key]) || I18N.fr[key] || key;
const tArr = (key) => { const v = t(key); return Array.isArray(v) ? v : [v]; };
const pick = (obj) => (obj && (obj[state.lang] || obj.fr)) || "";

let mascotIdx = 0;
function nextMascotLine() {
  const lines = tArr("mascot.lines");
  mascotIdx = (mascotIdx + 1) % lines.length;
  const b = $("#mascot-bubble");
  if (b) b.textContent = lines[mascotIdx];
}

/* ---------- i18n ---------- */
function applyLang() {
  document.documentElement.lang = state.lang;
  document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => { el.placeholder = t(el.dataset.i18nPlaceholder); });
  $("#lang-fr").classList.toggle("active", state.lang === "fr");
  $("#lang-en").classList.toggle("active", state.lang === "en");
  document.title = "Ahmed Boulama - Data & AI Engineer";
  renderAll();
  renderChatSuggestions();
  mascotIdx = -1;
  nextMascotLine();
  if (chatOpened && !chatWelcomed) addBotMessage(t("chat.welcome"));
}

/* ---------- Rendu ---------- */
function renderAll() {
  if (!state.profile) return;
  const p = state.profile;
  $("#hero-title").textContent = pick(p.title);
  $("#hero-headline").textContent = pick(p.headline);
  $("#hero-availability").textContent = pick(p.availability);
  $("#about-summary").textContent = pick(p.summary);
  $("#about-facts").innerHTML = `
    <div class="fact"><strong>${t("fact.location")}</strong>${p.location}</div>
    <div class="fact"><strong>${t("fact.availability")}</strong>${pick(p.availability)}</div>
    <div class="fact"><strong>${t("fact.target")}</strong>${(pick(p.targetRoles) || []).join(" · ")}</div>`;
  $("#hero-socials").innerHTML = socialLinks(p.contact);
  renderSkills();
  renderFilters();
  renderProjects();
  renderExperience();
  renderEducation();
  renderContact();
  $("#footer-text").textContent = `© ${new Date().getFullYear()} ${p.name} - ${t("chat.status")}`;
}

function socialLinks(c) {
  return `
    <a class="social-link" href="mailto:${c.email}">Email</a>
    <a class="social-link" href="${c.linkedin}" target="_blank" rel="noopener">LinkedIn</a>
    <a class="social-link" href="${c.github}" target="_blank" rel="noopener">GitHub</a>`;
}

function renderSkills() {
  $("#skills-grid").innerHTML = state.profile.skills.map((g) => `
    <div class="skill-card reveal visible">
      <h3>${pick(g.group)}</h3>
      <div class="chips">${g.items.map((s) => `<span class="chip">${s}</span>`).join("")}</div>
    </div>`).join("");
}

function allTags() {
  const set = new Set();
  state.projects.forEach((p) => p.tags.forEach((tag) => set.add(tag)));
  return [...set];
}

function renderFilters() {
  $("#project-filters").innerHTML =
    `<button class="filter-btn ${state.activeFilter === "all" ? "active" : ""}" data-filter="all">${t("projects.all")}</button>` +
    allTags().map((tag) =>
      `<button class="filter-btn ${state.activeFilter === tag ? "active" : ""}" data-filter="${tag}">${tag}</button>`).join("");
  document.querySelectorAll(".filter-btn").forEach((b) =>
    b.addEventListener("click", () => { state.activeFilter = b.dataset.filter; renderFilters(); renderProjects(); }));
}

function renderProjects() {
  const list = state.activeFilter === "all"
    ? state.projects
    : state.projects.filter((p) => p.tags.includes(state.activeFilter));
  $("#projects-grid").innerHTML = list.map((p) => `
    <article class="project-card reveal visible" data-id="${p.id}">
      <h3>${pick(p.title)}</h3>
      <p>${pick(p.description)}</p>
      <div class="project-metrics">${pick(p.metrics)}</div>
      <div class="chips">${p.tech.map((x) => `<span class="chip">${x}</span>`).join("")}</div>
      <span class="btn btn-ghost btn-sm">${t("projects.more")}</span>
    </article>`).join("");
  document.querySelectorAll(".project-card").forEach((card) =>
    card.addEventListener("click", () => openProjectModal(card.dataset.id)));
}

function openProjectModal(id) {
  const p = state.projects.find((x) => x.id === id);
  if (!p) return;
  const modal = document.createElement("div");
  modal.className = "project-modal";
  modal.innerHTML = `
    <div class="project-modal-box">
      <button class="modal-close" type="button">×</button>
      <h3>${pick(p.title)}</h3>
      <p>${pick(p.details)}</p>
      <div class="project-metrics">${pick(p.metrics)}</div>
      <div class="chips" style="margin-top:14px">${p.tech.map((x) => `<span class="chip">${x}</span>`).join("")}</div>
    </div>`;
  modal.addEventListener("click", (e) => { if (e.target === modal) modal.remove(); });
  modal.querySelector(".modal-close").addEventListener("click", () => modal.remove());
  document.body.appendChild(modal);
}

function renderExperience() {
  $("#timeline").innerHTML = state.experience.map((e) => `
    <div class="timeline-item reveal visible">
      <h3>${e.company} - ${pick(e.role)}</h3>
      <div class="meta">${pick(e.period)} · ${e.location}</div>
      <p>${pick(e.description)}</p>
      <ul>${(pick(e.bullets) || []).map((b) => `<li>${b}</li>`).join("")}</ul>
      <div class="chips">${e.tech.map((x) => `<span class="chip">${x}</span>`).join("")}</div>
    </div>`).join("");
}

function renderEducation() {
  const p = state.profile;
  $("#edu-grid").innerHTML = p.education.map((e) => `
    <div class="edu-card reveal visible">
      <h3>${pick(e.school)}</h3>
      <div class="degree">${pick(e.degree)}</div>
      <div class="period">${e.period}</div>
      <div class="courses">${pick(e.courses)}</div>
    </div>`).join("");
  $("#lang-grid").innerHTML = p.languages.map((l) =>
    `<div class="lang-card"><strong>${pick(l.name)}</strong> - ${pick(l.level)}</div>`).join("");
  $("#interests").innerHTML = (pick(p.interests) || []).map((i) => `<span class="chip">${i}</span>`).join("");
}

function renderContact() {
  const c = state.profile.contact;
  $("#contact-cards").innerHTML = `
    <a class="contact-card" href="mailto:${c.email}"><div class="label">${t("contact.email")}</div><div class="value">${c.email}</div></a>
    <a class="contact-card" href="tel:${c.phone.replace(/\s/g, "")}"><div class="label">${t("contact.phone")}</div><div class="value">${c.phone}</div></a>
    <a class="contact-card" href="${c.linkedin}" target="_blank" rel="noopener"><div class="label">${t("contact.linkedin")}</div><div class="value">/in/ahmed-hadi-goni-boulama</div></a>
    <a class="contact-card" href="${c.github}" target="_blank" rel="noopener"><div class="label">${t("contact.github")}</div><div class="value">/HGBAhmed</div></a>`;
}

/* ---------- Chatbot ---------- */
let chatOpened = false;
let chatWelcomed = false;

function toggleChat(open) {
  chatOpened = open;
  $("#chat-panel").hidden = !open;
  if (open && !chatWelcomed) {
    chatWelcomed = true;
    addBotMessage(t("chat.welcome"));
  }
  if (open) $("#chat-text").focus();
}

function addMessage(text, who, sources, mode) {
  const div = document.createElement("div");
  div.className = `chat-msg ${who}`;
  div.textContent = text;
  if (who === "bot" && mode) {
    const badge = document.createElement("span");
    badge.className = "chat-mode";
    badge.textContent = t("chat.badge." + mode) || mode;
    div.appendChild(badge);
  }
  if (sources && sources.length) {
    const src = document.createElement("span");
    src.className = "src";
    src.textContent = `${t("chat.sources")} ${sources.join(", ")}`;
    div.appendChild(src);
  }
  $("#chat-messages").appendChild(div);
  $("#chat-messages").scrollTop = $("#chat-messages").scrollHeight;
  return div;
}
const addBotMessage = (text, sources, mode) => addMessage(text, "bot", sources, mode);
const addUserMessage = (text) => addMessage(text, "user");

function renderChatSuggestions() {
  $("#chat-suggestions").innerHTML = t("chat.suggestions")
    .map((s) => `<button type="button" data-q="${s}">${s}</button>`).join("");
  document.querySelectorAll("#chat-suggestions button").forEach((b) =>
    b.addEventListener("click", () => sendChat(b.dataset.q)));
}

async function sendChat(message) {
  if (!message.trim()) return;
  addUserMessage(message);
  const typing = addMessage("…", "bot typing");
  try {
    const resp = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message, lang: state.lang })
    });
    if (!resp.ok) throw new Error(String(resp.status));
    const data = await resp.json();
    typing.remove();
    addBotMessage(data.answer, data.sources, data.mode);
  } catch (e) {
    typing.remove();
    addBotMessage(t("chat.error"));
  }
}

/* ---------- Init ---------- */
async function init() {
  const [profile, projects, experience] = await Promise.all([
    fetch("/data/profile.json").then((r) => r.json()),
    fetch("/data/projects.json").then((r) => r.json()),
    fetch("/data/experience.json").then((r) => r.json())
  ]);
  state.profile = profile;
  state.projects = projects;
  state.experience = experience;

  $("#lang-fr").addEventListener("click", () => { state.lang = "fr"; applyLang(); });
  $("#lang-en").addEventListener("click", () => { state.lang = "en"; applyLang(); });
  $("#burger").addEventListener("click", () => $("#nav-links").classList.toggle("open"));
  document.querySelectorAll("#nav-links a").forEach((a) =>
    a.addEventListener("click", () => $("#nav-links").classList.remove("open")));

  $("#chat-fab").addEventListener("click", () => toggleChat($("#chat-panel").hidden));
  $("#hero-chat").addEventListener("click", () => toggleChat(true));
  $("#chat-close").addEventListener("click", () => toggleChat(false));
  $("#chat-form").addEventListener("submit", (e) => {
    e.preventDefault();
    const input = $("#chat-text");
    sendChat(input.value);
    input.value = "";
  });

  applyLang();

  /* ---------- CV à accès contrôlé ---------- */
  const cvModal = $("#cv-modal");
  let cvPoll = null;
  const stopCvPolling = () => { if (cvPoll) { clearInterval(cvPoll); cvPoll = null; } };

  async function refreshCvStatus() {
    try {
      const resp = await fetch("/api/cv/status");
      const data = await resp.json();
      const btn = $("#cv-btn");
      if (data.status === "approved") {
        btn.classList.add("cv-ready");
        btn.textContent = t("nav.cv_ready");
      } else {
        btn.classList.remove("cv-ready");
        btn.textContent = t("nav.cv");
      }
      return data.status || "none";
    } catch (e) {
      return "none";
    }
  }

  function startCvPolling() {
    stopCvPolling();
    cvPoll = setInterval(async () => {
      const status = await refreshCvStatus();
      const el = $("#cv-status");
      if (status === "approved") {
        stopCvPolling();
        el.textContent = t("cv.approved");
        setTimeout(() => { closeCvModal(); tryCvDownload(); }, 700);
      } else if (status === "pending") {
        el.textContent = t("cv.pending");
      } else if (status === "rejected") {
        stopCvPolling();
        el.textContent = t("cv.rejected");
      }
    }, 4000);
  }

  const openCvModal = (msg) => { cvModal.hidden = false; if (msg) $("#cv-status").textContent = msg; startCvPolling(); };
  const closeCvModal = () => { cvModal.hidden = true; stopCvPolling(); };
  $("#cv-modal-close").addEventListener("click", closeCvModal);
  cvModal.addEventListener("click", (e) => { if (e.target === cvModal) closeCvModal(); });
  refreshCvStatus();

  async function tryCvDownload() {
    try {
      const resp = await fetch("/api/cv/download");
      if (resp.ok) {
        const blob = await resp.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = "CV-Ahmed-Boulama.pdf";
        a.click();
        URL.revokeObjectURL(url);
        return;
      }
      const data = await resp.json().catch(() => ({}));
      const msg = data.status === "pending" ? t("cv.pending")
                : data.status === "rejected" ? t("cv.rejected")
                : t("cv.none");
      openCvModal(msg);
    } catch (e) {
      openCvModal(t("cv.none"));
    }
  }
  $("#cv-btn").addEventListener("click", tryCvDownload);
  $("#cv-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    $("#cv-status").textContent = "";
    try {
      const resp = await fetch("/api/cv/request", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email: $("#cv-email").value.trim(),
          name: $("#cv-name").value.trim(),
          company: $("#cv-company").value.trim()
        })
      });
      const data = await resp.json().catch(() => ({}));
      $("#cv-status").textContent = resp.ok ? t("cv.sent") : (data.error || t("chat.error"));
    } catch (err) {
      $("#cv-status").textContent = t("chat.error");
    }
  });

  const mascot = $("#mascot");
  mascot.addEventListener("click", () => {
    mascot.classList.remove("wave");
    void mascot.offsetWidth; /* relance l'animation CSS */
    mascot.classList.add("wave");
    nextMascotLine();
    setTimeout(() => mascot.classList.remove("wave"), 1400);
  });
  setInterval(() => { if (!document.hidden) nextMascotLine(); }, 5000);

  const io = new IntersectionObserver((entries) => {
    entries.forEach((en) => { if (en.isIntersecting) { en.target.classList.add("visible"); io.unobserve(en.target); } });
  }, { threshold: 0.12 });
  document.querySelectorAll(".reveal").forEach((el) => io.observe(el));
}

document.addEventListener("DOMContentLoaded", init);
