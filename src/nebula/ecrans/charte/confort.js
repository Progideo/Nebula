(() => {
  "use strict";
  const $ = (choix, dans = document) => dans.querySelector(choix);
  const tous = (choix, dans = document) => [...dans.querySelectorAll(choix)];
  const carte = $("#dessin");
  let echelle = 1;

  const heures = () => {
    for (const t of tous("time[datetime]")) {
      const d = new Date(t.dateTime);
      if (isNaN(d)) continue;
      t.title = t.textContent;  // L'heure UTC reste lisible au survol.
      t.textContent = d.toLocaleString("fr-FR", { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
    }
    for (const fin of tous(".echeance time")) {
      const reste = Math.floor((new Date(fin.dateTime) - Date.now()) / 60000);
      if (reste >= 0) fin.textContent += reste >= 1440 ? ` (dans ${Math.floor(reste / 1440)} j ${Math.floor(reste % 1440 / 60)} h)`
      : reste >= 60 ? ` (dans ${Math.floor(reste / 60)} h ${String(reste % 60).padStart(2, "0")})` : ` (dans ${reste} min)`;
    }
  };
  const devoiler = () => tous(".avec-script").forEach(e => { e.hidden = false; });
  heures(); devoiler();
  document.addEventListener("click", e => {
    for (const menu of tous(".menu-outils[open], .menu-carte[open], .plein-ecran[open]")) if (!menu.contains(e.target)) menu.open = false;
    const menu = $("#menu");
    if (menu?.checked && !e.target.closest("#entete")) menu.checked = false;
  });
  document.addEventListener("keydown", e => {
    if (e.key === "Escape") { tous(".menu-outils[open], .menu-carte[open], .plein-ecran[open]").forEach(m => { m.open = false; }); if ($("#menu")) $("#menu").checked = false; }
  });
  // Le sommaire d'un compte rendu montre la rubrique qu'on lit.
  const rubriques = tous(".sommaire a[href^='#']").map(a => [a, $(a.getAttribute("href"))]).filter(([, r]) => r);
  if (rubriques.length) {
    const lire = () => {
      const vue = rubriques.filter(([, r]) => r.getBoundingClientRect().top < innerHeight / 3).pop() || rubriques[0];
      for (const [a] of rubriques) if (a === vue[0]) a.setAttribute("aria-current", "true"); else a.removeAttribute("aria-current");
    };
    lire(); addEventListener("scroll", lire, { passive: true });
  }
  // Une date se choisit à l'heure de l'appareil ; le site la reçoit et la rend en UTC.
  for (const champ of tous("input[type=datetime-local]")) {
    const envoi = document.createElement("input"), utc = champ.value && new Date(champ.value + "Z");
    envoi.type = "hidden"; envoi.name = champ.name; champ.removeAttribute("name"); champ.after(envoi);
    if (utc && !isNaN(utc)) champ.value = new Date(utc - utc.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
    $(".fuseau", champ.closest("label")).textContent = "votre heure locale";
    champ.form.addEventListener("submit", () => { envoi.value = champ.value && new Date(champ.value).toISOString().slice(0, 16); });
  }
  // Création d'une partie : le mode le plus dur décoche la diplomatie, à recocher au besoin, et fixe le nombre de joueurs.
  const mode = $("select[name=mode]");
  if (mode) {
    const tailles = () => tous(".mode-standard input").forEach(n => { n.disabled = mode.value === "cruel"; });
    mode.addEventListener("change", () => { mode.form.elements.diplomatie.checked = mode.value !== "cruel"; tailles(); });
    tailles();
  }
  $("#choix-tour")?.addEventListener("change", e => e.target.form.submit());
  if (!carte) return;

  const dessin = () => $("svg", carte);
  const taille = () => { const v = dessin()?.viewBox.baseVal; return v ? [v.width, v.height] : [1, 1]; };
  const appliquer = () => {
    const [l, h] = taille(), s = dessin();
    if (!s) return;
    s.setAttribute("width", l * echelle); s.setAttribute("height", h * echelle);
  };
  const zoomer = (facteur, x = carte.clientWidth / 2, y = carte.clientHeight / 2) => {
    const avant = echelle, s = dessin();
    if (!s) return;
    const r = s.getBoundingClientRect(), c = carte.getBoundingClientRect();
    const px = (x + c.left - r.left) / avant, py = (y + c.top - r.top) / avant;
    echelle = Math.min(3, Math.max(.15, echelle * facteur));
    appliquer();
    carte.scrollLeft = px * echelle - x; carte.scrollTop = py * echelle - y;
  };
  const recentrer = () => {
    const m = $('[aria-current="true"], .etape', carte);
    if (!m) return;
    const r = m.getBoundingClientRect(), c = carte.getBoundingClientRect();
    carte.scrollLeft += r.left + r.width / 2 - c.left - c.width / 2;
    carte.scrollTop += r.top + r.height / 2 - c.top - c.height / 2;
  };
  const visible = () => {
    const m = $('[aria-current="true"]', carte);
    if (!m) return true;
    const r = m.getBoundingClientRect(), c = carte.getBoundingClientRect();
    return r.left >= c.left && r.right <= c.right && r.top >= c.top && r.bottom <= c.bottom;
  };

  // Un ordre ouvert qui vise un monde : le clic sur la carte choisit la destination.
  const cible = () => {
    const ordre = tous(".choix.vers-monde:checked").find(c => c.offsetParent);  // Sans boîte affichée, son icône est repliée.
    return ordre ? $("select[name=cible]", ordre.nextElementSibling.nextElementSibling) : $(".saisie.vers-monde select[name=cible]");
  };
  const montrer = () => {
    const s = cible(), choix = s ? new Set([...s.options].map(o => o.value)) : new Set();
    for (const m of tous(".monde", carte)) m.classList.toggle("cible", choix.has(m.dataset.monde));
  };

  // Une quantité se règle aussi au doigt ; « Max » suit ce que le rapport publie.
  let rang = 0;
  const quantites = () => {
    for (const champ of tous(".saisie-ordre input[name=quantite]")) {
      const max = Number(champ.closest(".saisie-ordre").dataset.max || 0), pas = document.createElement("span");
      const nom = champ.closest("label");
      pas.className = "pas"; champ.id ||= `quantite-${++rang}`; nom.htmlFor = champ.id;
      if (max) { const borne = document.createElement("small"); borne.textContent = `${max} au maximum`; nom.append(borne); }
      for (const [texte, nom, agir] of [["−", "Un de moins", () => champ.stepDown()], ["+", "Un de plus", () => champ.stepUp()],
        ...(max ? [["Max", `Le maximum : ${max}`, () => { champ.value = max; }]] : [])]) {
        const b = document.createElement("button");
        b.type = "button"; b.textContent = texte; b.setAttribute("aria-label", nom);
        b.addEventListener("click", () => { champ.value ||= 0; agir(); });
        pas.append(b);
      }
      nom.after(pas); pas.firstChild.after(champ);
    }
  };

  // Mode Legacy : le texte des ordres reste celui du joueur tant qu'il ne l'enregistre pas, quel que soit le monde qu'il regarde.
  const zone = () => $("#texte");
  // `refuse` : le serveur a remontré ce texte sans l'enregistrer.
  const change = t => !!t && ("refuse" in t.dataset || !t.readOnly && t.value !== t.defaultValue);
  const signaler = () => {
    const mot = $("#texte-modifie");
    if (mot) { mot.textContent = change(zone()) ? "Modifié, pas encore enregistré" : "Enregistré"; mot.classList.toggle("condition", change(zone())); }
  };
  const allerEn = (t, place) => {
    t.setSelectionRange(place, place);
    const ligne = t.value.slice(0, place).split("\n").length - 1;
    t.scrollTop = ligne * parseFloat(getComputedStyle(t).lineHeight); t.scrollLeft = 0;
  };
  const allerAuMonde = monde => {
    const t = zone(), place = t && monde ? t.value.indexOf(`(@M_${monde}@)`) : -1;
    if (place >= 0) allerEn(t, t.value.lastIndexOf("\n", place) + 1);
  };
  let sortie = false;  // Un enregistrement ou un téléchargement quitte la page sans rien perdre.
  addEventListener("beforeunload", e => { if (!sortie && change(zone())) e.preventDefault(); });
  document.addEventListener("input", e => { if (e.target === zone()) signaler(); });

  let demande = 0, ecrit = false, depose = null;
  const poser = (texte, adresse, empiler) => {
    const page = new DOMParser().parseFromString(texte, "text/html");
    if (!$("#dessin", page) || !$("#panneau", page)) { location.assign(adresse); return; }
    const x = carte.scrollLeft, y = carte.scrollTop;
    // Après un ordre préparé sur le même monde, l'œil reste où il était, et l'icône ouverte le reste.
    const monde = () => $('[aria-current="true"]', carte)?.dataset.monde, ici = monde(), ouverte = $(".bascule[name=piece]:checked")?.id;
    const volets = [$("#panneau"), document.scrollingElement], hauts = volets.map(v => v.scrollTop);
    const lu = zone(), garde = change(lu) && !texteEcrit && [lu.value, lu.selectionStart, lu.scrollTop, "refuse" in lu.dataset, tous("input[type=hidden]", lu.form).map(c => [c.name, c.value])];
    const surOrdres = lu && $("#ong-ordres")?.checked;
    const repere = tous(".monde", carte).find(m => m.dataset.monde !== depose), avant = repere?.getBoundingClientRect();
    depose = null;
    for (const id of ["entete", "recherche", "dessin", "legende", "placement", "fin-placement", "panneau"]) {
      const neuf = $("#" + id, page), vieux = $("#" + id);
      if (neuf && vieux) vieux.replaceChildren(...neuf.childNodes);
    }
    document.title = page.title;
    if (empiler) history.pushState(null, "", adresse);
    appliquer(); carte.scrollLeft = x; carte.scrollTop = y;
    // Une rangée ajoutée au bord ne doit pas faire sauter la carte sous le doigt.
    const apres = repere && $(`.monde[data-monde="${CSS.escape(repere.dataset.monde)}"]`, carte)?.getBoundingClientRect();
    if (apres) { carte.scrollLeft += apres.left - avant.left; carte.scrollTop += apres.top - avant.top; }
    if (!visible()) recentrer();
    if (zone()) {
      if (garde) {
        zone().value = garde[0]; zone().setSelectionRange(garde[1], garde[1]); zone().scrollTop = garde[2];
        if (garde[3]) zone().dataset.refuse = "";
        // Le texte reste lié au brouillon d'où il vient : si un autre onglet l'a changé, le serveur le verra et préviendra.
        for (const [nom, valeur] of garde[4]) zone().form.elements[nom].value = valeur;
      }
      if (surOrdres && ici !== monde()) $("#ong-ordres").checked = true;  // Choisir un monde sur la carte y mène dans le texte.
      if (ici !== monde() || !lu || !surOrdres) allerAuMonde(zone().dataset.monde);
      else if (!garde && texteEcrit) zone().scrollTop = lu.scrollTop;
      signaler();
    }
    const reste = ecrit && ici && ici === monde();
    const rouvrir = reste && ouverte && document.getElementById(ouverte);
    if (rouvrir) rouvrir.checked = true;
    volets.forEach((v, i) => { v.scrollTop = reste ? hauts[i] : i ? v.scrollTop : 0; });
    const vise = $("#panneau .vise");
    if (vise && !reste) vise.scrollIntoView({ block: "nearest" });
    heures(); devoiler(); quantites(); montrer();
  };
  let texteEcrit = false;  // Le texte part au serveur : sa réponse fera foi.
  // Panne, réseau coupé, ou renvoi vers la connexion : quitter la page effacerait le texte du joueur.
  const texteRecu = reponse => reponse.ok && (!reponse.redirected || /\/(carte|envoi|simulation)$/.test(new URL(reponse.url).pathname));
  const garderLeTexte = () => {
    const mot = $("#texte-modifie");
    sortie = false; zone().readOnly = false;
    mot.textContent = "Non enregistré : le site ne répond pas, ou vous êtes déconnecté. Votre texte est toujours là : réessayez dans un instant.";
    mot.classList.add("condition"); mot.scrollIntoView({ block: "nearest" });
  };
  const aller = async (adresse, options, empiler = true) => {
    const numero = ++demande;
    $("#panneau").setAttribute("aria-busy", "true");
    try {
      const reponse = await fetch(adresse, options);
      const texte = await reponse.text();
      if (numero !== demande) return;
      if (texteEcrit && !texteRecu(reponse)) { garderLeTexte(); return; }
      if (!reponse.ok) { location.assign(options ? location.href : adresse); return; }
      // Un texte refusé revient sans redirection : l'adresse de l'envoi ne se visite pas, on garde celle de la carte.
      poser(texte, options && !reponse.redirected ? location.href : reponse.url, empiler);
      sortie = false;
    } catch { if (texteEcrit) garderLeTexte(); else location.assign(options ? location.href : adresse); }
    finally { if (numero === demande) $("#panneau").removeAttribute("aria-busy"); }
  };
  const interne = a => new URL(a, location.href).pathname === location.pathname;

  let glisse = null, bouge = false, porte = null;
  // Les traits attachés au monde porté : leurs bouts suivent, une amorce de bord suit en entier.
  const attaches = ident => tous("[data-a]", carte).filter(n => n.dataset.a === ident || n.dataset.b === ident).map(n => {
    const bout = n.dataset.a === ident ? "1" : "2", x = Number(n.getAttribute("x" + bout)), y = Number(n.getAttribute("y" + bout));
    return (dx, dy) => {
      if ("b" in n.dataset) { n.setAttribute("x" + bout, x + dx); n.setAttribute("y" + bout, y + dy); }
      else n.setAttribute("transform", `translate(${dx} ${dy})`);
    };
  });
  const porter = (dx, dy) => {
    porte.m.setAttribute("transform", `translate(${dx} ${dy})`);
    porte.traits ??= attaches(porte.m.dataset.monde);
    porte.traits.forEach(suivre => suivre(dx, dy));
  };
  // Mode « Déplacer les mondes » : le monde suit le pointeur et se pose sur la case libre qui est dessous.
  const poserMonde = e => {
    const { m } = porte, jeton = $("#placer")?.dataset.jeton;
    const libre = document.elementsFromPoint(e.clientX, e.clientY).map(n => n.closest(".case")).find(Boolean);
    m.classList.remove("glissant");
    const pose = bouge && libre && jeton && !ecrit;
    if (bouge && !pose) porter(0, 0);
    porte = null;
    if (!pose) return;
    depose = m.dataset.monde; ecrit = true;
    const champs = new URLSearchParams({ jeton, monde: m.dataset.monde, x: libre.dataset.x, y: libre.dataset.y });
    aller(location.pathname + "/placer", { method: "POST", body: champs }).finally(() => { ecrit = false; });
  };
  document.addEventListener("click", e => {
    if (bouge) { e.preventDefault(); bouge = false; return; }
    const outil = e.target.closest("[data-zoom], [data-recentrer], [data-tout]");
    if (outil) {
      if (outil.dataset.zoom) zoomer(Number(outil.dataset.zoom));
      else if ("tout" in outil.dataset) {
        echelle = Math.min(1.5, ajuster()); appliquer();
      } else recentrer();
      return;
    }
    const icone = e.target.closest(".tuile, .outil, .geste[for], .sous-onglets label:not(.fermer)"), choisie = icone && document.getElementById(icone.htmlFor);
    if (choisie?.checked) {  // Un second clic sur une icône ouverte la referme.
      e.preventDefault();
      if (choisie.name === "piece") $("#p-aucune").checked = true; else choisie.checked = false;
      montrer(); return;
    }
    const ligne = e.target.closest("[data-ligne]");
    if (ligne && zone()) {
      e.preventDefault();
      allerEn(zone(), zone().value.split("\n").slice(0, ligne.dataset.ligne - 1).join("\n").length + (ligne.dataset.ligne > 1));
      zone().focus({ preventScroll: true }); zone().scrollIntoView({ block: "nearest" });
      return;
    }
    const lien = e.target.closest("a");
    if (!lien || e.button || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    const adresse = lien.getAttribute("href"), monde = lien.dataset.monde, choix = cible();
    if (monde && choix && [...choix.options].some(o => o.value === monde)) {
      e.preventDefault(); choix.value = monde;
      const suite = $("input[name=quantite], button", choix.form);
      if (suite) suite.focus();
      return;
    }
    if (!adresse || adresse.startsWith("#") || !interne(adresse)) return;
    e.preventDefault();
    if (texteEcrit) return;  // Changer de monde maintenant ferait oublier la réponse à l'enregistrement.
    aller(adresse);
    if (monde && $("#feuille-basse")?.checked) $("#feuille-mi").checked = true;  // Sur un téléphone, choisir un monde rouvre sa fiche.
  });
  document.addEventListener("submit", e => {
    const f = e.target, bouton = e.submitter, action = bouton?.getAttribute("formaction") || f.getAttribute("action");
    if (action.endsWith("/exporter") || f.enctype === "multipart/form-data") {  // Fichier remis ou reçu : le navigateur s'en charge.
      sortie = action.endsWith("/exporter"); setTimeout(() => { sortie = false; }, 1000);
      return;
    }
    if (f.closest("#entete") || !new URL(action, location.href).pathname.startsWith(location.pathname)) return;
    e.preventDefault();
    if (ecrit) return;  // Un double clic ne prépare pas deux fois le même ordre.
    const champs = new URLSearchParams(new FormData(f));
    if (bouton?.name) champs.append(bouton.name, bouton.value);
    if (f.method === "get") aller(action + "?" + champs);
    else {
      ecrit = true; texteEcrit = f.id === "texte-des-ordres"; sortie = texteEcrit;
      if (texteEcrit) zone().readOnly = true;  // Ce qui serait tapé avant la réponse disparaîtrait avec elle.
      aller(action, { method: "POST", body: champs }).finally(() => { ecrit = texteEcrit = false; setTimeout(() => { sortie = false; }, 1000); });
    }
  });
  addEventListener("popstate", () => { if (!texteEcrit) aller(location.href, undefined, false); });
  let clavier = false;  // Le dernier geste : ":focus-visible" ne le dit pas de la même façon dans Safari.
  addEventListener("keydown", () => { clavier = true; }, true);
  addEventListener("pointerdown", () => { clavier = false; }, true);
  document.addEventListener("change", e => {
    // Choisi à la souris ou au doigt, le mode se lit aussitôt sur la carte ; au clavier, les flèches passent par chacun.
    if (e.target.name === "mode" && !clavier) e.target.closest("details").open = false;
    if (!e.target.matches(".bascule")) return;
    if (e.target.name === "feuille") requestAnimationFrame(recentrer);  // La place laissée à la carte vient de changer.
    if (e.target.name === "piece") tous(".choix:checked").forEach(c => { c.checked = false; });
    montrer();
  });

  carte.addEventListener("pointerdown", e => {
    bouge = false;
    if (e.button || !e.isPrimary) return;
    const m = e.target.closest(".mobile");
    if (m) { porte = { m, x: e.clientX, y: e.clientY }; return; }
    if (e.pointerType === "touch") return;
    glisse = [e.clientX, e.clientY, carte.scrollLeft, carte.scrollTop];
  });
  addEventListener("pointermove", e => {
    if (porte && e.isPrimary) {
      const dx = e.clientX - porte.x, dy = e.clientY - porte.y;
      if (!bouge && Math.hypot(dx, dy) < 6) return;
      bouge = true; porte.m.classList.add("glissant");
      porter(dx / echelle, dy / echelle);
      return;
    }
    if (!glisse) return;
    const dx = e.clientX - glisse[0], dy = e.clientY - glisse[1];
    if (!bouge && Math.hypot(dx, dy) < 6) return;
    bouge = true; carte.classList.add("glisse");
    carte.scrollLeft = glisse[2] - dx; carte.scrollTop = glisse[3] - dy;
  });
  // Au doigt, la carte défile, sauf quand le geste part d'un monde à déplacer.
  let doigt = false;
  carte.addEventListener("touchstart", e => { doigt = e.touches.length === 1 && !!e.target.closest(".mobile"); }, { passive: true });
  carte.addEventListener("touchmove", e => { if (doigt) e.preventDefault(); }, { passive: false });
  addEventListener("pointercancel", () => {
    if (porte && bouge) { porter(0, 0); porte.m.classList.remove("glissant"); }
    porte = glisse = null; bouge = false;
  });
  addEventListener("pointerup", e => {
    if (!e.isPrimary) return;
    if (porte) poserMonde(e);
    glisse = null; carte.classList.remove("glisse");
    setTimeout(() => { bouge = false; });
  });
  carte.addEventListener("dragstart", e => e.preventDefault());
  carte.addEventListener("wheel", e => {
    if (e.shiftKey) return;
    e.preventDefault();
    const c = carte.getBoundingClientRect();
    zoomer(Math.exp(-Math.max(-60, Math.min(60, e.deltaY)) / 300), e.clientX - c.left, e.clientY - c.top);
  }, { passive: false });
  document.addEventListener("keydown", e => {
    // Dans un champ, Échap garde son sens : il ne ferme pas la fiche.
    const saisie = document.activeElement.matches("select, textarea, input:not([type=radio], [type=checkbox])");
    const ouverte = e.key === "Escape" && !saisie && $(".bascule[name=piece]:checked:not(#p-aucune)");
    if (ouverte) {
      $("#p-aucune").checked = true; tous(".choix:checked").forEach(c => { c.checked = false; });
      ouverte.focus(); montrer(); return;
    }
    // Safari arrête les flèches au premier formulaire rencontré : on passe donc soi-même à la tuile ou à l'ordre voisin.
    const pas = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key], bouton = e.target;
    if (pas && bouton.matches?.("#panneau .bascule[type=radio]") && !(e.ctrlKey || e.metaKey || e.altKey)) {
      const groupe = tous("#panneau .bascule[type=radio]").filter(r => r.name === bouton.name && r.getClientRects().length);
      const voisin = groupe[(groupe.indexOf(bouton) + pas + groupe.length) % groupe.length];
      e.preventDefault();
      if (voisin && voisin !== bouton) { voisin.checked = true; voisin.focus(); voisin.dispatchEvent(new Event("change", { bubbles: true })); }
      return;
    }
    if (e.key === "/" && !/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)) {
      const c = $(".recherche input[type=search]");
      if (c) { e.preventDefault(); c.focus(); c.select(); }
    }
  });
  document.addEventListener("input", e => {
    if (e.target.id !== "filtre-texte") return;
    const mots = e.target.value.toLocaleLowerCase("fr").split(/\s+/).filter(Boolean);
    for (const li of tous(".flottes li")) {
      const t = li.textContent.toLocaleLowerCase("fr");
      li.hidden = !mots.every(m => t.includes(m));
    }
  });
  const ajuster = () => {
    const [l, h] = taille();
    return Math.min((carte.clientWidth - 6) / l, (carte.clientHeight - 6) / h);
  };
  echelle = Math.min(1.2, Math.max(.75, ajuster())); appliquer(); recentrer(); quantites(); montrer();
  if (new URLSearchParams(location.search).has("monde")) allerAuMonde(zone()?.dataset.monde);
  signaler();
})();
