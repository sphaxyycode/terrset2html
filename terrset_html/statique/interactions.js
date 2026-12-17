/* terrset2html : tri des tableaux, survol des matrices, transposition, export CSV et PNG.
   JavaScript sans dépendance ; la page reste lisible si le script est désactivé. */
(function () {
  "use strict";

  var LANGUE = document.documentElement.lang || "fr";

  function valeur(td) {
    var v = td.getAttribute("data-v");
    if (v === null || v === "") v = td.textContent.trim();
    var n = Number(v);
    return v !== "" && !isNaN(n) ? n : v.toLowerCase();
  }

  /* ---------- tri des colonnes ---------- */
  function trier(th) {
    var table = th.closest("table");
    var tbody = table.tBodies[0];
    var idx = Array.prototype.indexOf.call(th.parentNode.children, th);
    var sens = th.getAttribute("aria-sort") === "ascending" ? "descending" : "ascending";
    table.querySelectorAll("thead th").forEach(function (x) { if (x.hasAttribute("aria-sort")) x.setAttribute("aria-sort", "none"); });
    th.setAttribute("aria-sort", sens);
    var lignes = Array.prototype.slice.call(tbody.rows);
    lignes.sort(function (a, b) {
      var x = valeur(a.cells[idx]), y = valeur(b.cells[idx]);
      var r;
      if (typeof x === "number" && typeof y === "number") r = x - y;
      else r = String(x).localeCompare(String(y), LANGUE, { numeric: true });
      return sens === "ascending" ? r : -r;
    });
    lignes.forEach(function (l) { tbody.appendChild(l); });
  }
  document.querySelectorAll("table.triable thead th[aria-sort]").forEach(function (th) {
    th.addEventListener("click", function () { trier(th); });
    th.addEventListener("keydown", function (e) {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); trier(th); }
    });
  });

  /* ---------- survol des matrices : ligne, colonne et info-bulle ---------- */
  var bulle = document.getElementById("bulle");
  function placerBulle(e) {
    if (bulle.hidden) return;
    var x = e.clientX + 14, y = e.clientY + 16;
    if (x + bulle.offsetWidth > window.innerWidth - 8) x = e.clientX - bulle.offsetWidth - 10;
    bulle.style.left = x + "px";
    bulle.style.top = y + "px";
  }
  document.querySelectorAll(".figure-matrice svg").forEach(function (svg) {
    svg.addEventListener("mouseover", function (e) {
      var g = e.target.closest(".cel");
      if (!g) return;
      bulle.textContent = g.getAttribute("data-info");
      bulle.hidden = false;
      placerBulle(e);
    });
    svg.addEventListener("mousemove", placerBulle);
    svg.addEventListener("mouseleave", function () { bulle.hidden = true; });
  });
  function marquer(table, l, c, on) {
    table.querySelectorAll('[data-l="' + l + '"], [data-c="' + c + '"]').forEach(function (x) {
      x.classList.toggle("survol", on);
    });
  }
  document.querySelectorAll("table.matrice").forEach(function (table) {
    table.addEventListener("mouseover", function (e) {
      var td = e.target.closest("td.cell");
      if (!td) return;
      marquer(table, td.dataset.l, td.dataset.c, true);
      td.classList.add("actif");
      bulle.textContent = td.dataset.info;
      bulle.hidden = false;
    });
    table.addEventListener("mousemove", placerBulle);
    table.addEventListener("mouseout", function (e) {
      var td = e.target.closest("td.cell");
      if (!td) return;
      marquer(table, td.dataset.l, td.dataset.c, false);
      td.classList.remove("actif");
      bulle.hidden = true;
    });
  });

  /* ---------- transposition (deux vues préparées à la génération) ---------- */
  document.querySelectorAll('button[data-action="transposer"]').forEach(function (b) {
    b.addEventListener("click", function () {
      var vues = document.getElementById(b.dataset.cible).querySelectorAll(".vue");
      vues.forEach(function (v) { v.hidden = !v.hidden; });
    });
  });

  /* ---------- export CSV du tableau visible (français : « ; » et virgule décimale ; anglais : « , » et point) ---------- */
  var SEP = LANGUE === "en" ? "," : ";", DECIMALE = LANGUE === "en" ? "." : ",";
  function csvCellule(t) {
    t = t.replace(/\s+/g, " ").trim();
    return /[",;\n]/.test(t) && (t.indexOf(SEP) >= 0 || /["\n]/.test(t)) ? '"' + t.replace(/"/g, '""') + '"' : t;
  }
  function texteCellule(c) {
    var v = c.getAttribute("data-v");
    if (v !== null && v !== "" && !isNaN(Number(v))) return String(v).replace(".", DECIMALE);
    return c.textContent;
  }
  document.querySelectorAll('button[data-action="csv"]').forEach(function (b) {
    b.addEventListener("click", function () {
      var bloc = document.getElementById(b.dataset.cible);
      var table = Array.prototype.find.call(bloc.querySelectorAll("table"), function (t) { return !t.closest("[hidden]"); });
      if (!table) return;
      var lignes = Array.prototype.map.call(table.rows, function (tr) {
        return Array.prototype.map.call(tr.cells, function (c) {
          var s = csvCellule(c.closest("thead") ? c.textContent : texteCellule(c));
          var n = c.colSpan > 1 ? new Array(c.colSpan).join(SEP) : "";
          return s + n;
        }).join(SEP);
      });
      var blob = new Blob(["﻿" + lignes.join("\r\n")], { type: "text/csv;charset=utf-8" });
      telecharger(blob, (b.dataset.nom || "tableau") + ".csv");
    });
  });

  function telecharger(blob, nom) {
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = nom;
    document.body.appendChild(a);
    a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 0);
  }

  /* ---------- export PNG ----------
     Matrice : la figure SVG (autonome) est dessinée telle quelle dans un canevas.
     Autres blocs : le bloc est recopié avec la feuille de style de la page dans un
     SVG <foreignObject>, puis dessiné de la même façon. Résolution doublée. */
  var ECHELLE = 2;
  var SVGNS = "http://www.w3.org/2000/svg";

  function svgVersPng(texteSvg, largeur, hauteur, nom) {
    var img = new Image();
    var secours = function () {
      // navigateur qui refuse le dessin (Safari avec <foreignObject>) : on livre l'image en SVG
      telecharger(new Blob([texteSvg], { type: "image/svg+xml" }), nom + ".svg");
    };
    img.onload = function () {
      var c = document.createElement("canvas");
      c.width = Math.round(largeur * ECHELLE);
      c.height = Math.round(hauteur * ECHELLE);
      var ctx = c.getContext("2d");
      ctx.fillStyle = "#ffffff";
      ctx.fillRect(0, 0, c.width, c.height);
      ctx.drawImage(img, 0, 0, c.width, c.height);
      try {
        c.toBlob(function (png) { if (png) telecharger(png, nom + ".png"); else secours(); }, "image/png");
      } catch (err) { secours(); }
    };
    img.onerror = secours;
    img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(texteSvg);
  }

  // polices intégrées à la page (style LaTeX) : recopiées dans l'image, sinon elle ne les voit pas
  function cssPolices() {
    var s = document.getElementById("polices");
    return s ? s.textContent : "";
  }

  function figureEnPng(svg, nom) {
    var vb = svg.viewBox.baseVal;
    var clone = svg.cloneNode(true);
    clone.setAttribute("xmlns", SVGNS);
    var css = cssPolices();
    if (css) {
      var st = document.createElementNS(SVGNS, "style");
      st.textContent = css;
      clone.insertBefore(st, clone.firstChild);
    }
    clone.setAttribute("width", vb.width);
    clone.setAttribute("height", vb.height);
    svgVersPng(new XMLSerializer().serializeToString(clone), vb.width, vb.height, nom);
  }

  function blocEnPng(bloc, nom) {
    var marge = 16;
    var clone = bloc.cloneNode(true);
    clone.querySelectorAll(".outils, [hidden]").forEach(function (x) { x.remove(); });
    clone.querySelectorAll(".survol, .actif").forEach(function (x) { x.classList.remove("survol", "actif"); });
    if (clone.tagName === "DETAILS") clone.open = true;
    clone.querySelectorAll("details").forEach(function (d) { d.open = true; });
    clone.querySelectorAll(".defile").forEach(function (d) { d.style.overflow = "visible"; });
    clone.style.margin = "0";
    // largeur : celle du bloc, élargie si un tableau déborde de sa zone de défilement
    var largeur = bloc.getBoundingClientRect().width;
    bloc.querySelectorAll(".defile").forEach(function (d) {
      largeur = Math.max(largeur, largeur + d.scrollWidth - d.clientWidth);
    });
    var corps = getComputedStyle(document.body);
    var cadre = document.createElement("div");
    cadre.style.cssText = "position:absolute;left:-100000px;top:0;background:#fff;box-sizing:content-box;" +
      "padding:" + marge + "px;width:" + Math.ceil(largeur) + "px;font-family:" + corps.fontFamily +
      ";font-size:" + corps.fontSize + ";line-height:" + corps.lineHeight + ";color:" + corps.color;
    cadre.appendChild(clone);
    document.body.appendChild(cadre);
    var W = Math.ceil(cadre.offsetWidth), H = Math.ceil(cadre.offsetHeight);
    document.body.removeChild(cadre);
    cadre.style.position = "static";
    cadre.style.left = "0";
    var style = document.createElement("style");
    style.textContent = Array.prototype.map.call(document.querySelectorAll("style"), function (s) { return s.textContent; }).join("\n");
    cadre.insertBefore(style, cadre.firstChild);
    var texte = '<svg xmlns="' + SVGNS + '" width="' + W + '" height="' + H + '">' +
      '<foreignObject x="0" y="0" width="100%" height="100%">' +
      new XMLSerializer().serializeToString(cadre) + "</foreignObject></svg>";
    svgVersPng(texte, W, H, nom);
  }

  document.querySelectorAll('button[data-action="png"]').forEach(function (b) {
    b.addEventListener("click", function () {
      var bloc = document.getElementById(b.dataset.cible);
      var nom = b.dataset.nom || "figure";
      var figure = Array.prototype.find.call(bloc.querySelectorAll(".figure-matrice svg"), function (s) { return !s.closest("[hidden]"); });
      if (figure) figureEnPng(figure, nom);
      else blocEnPng(bloc, nom);
    });
  });

  /* ---------- impression : déplier les sections repliées ---------- */
  window.addEventListener("beforeprint", function () {
    document.querySelectorAll("details").forEach(function (d) { d.open = true; });
  });
})();
