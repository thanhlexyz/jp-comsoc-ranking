(function () {
	var STEP_X = 160, STEP_Y = 80;

	function wideTable() {
		var best = null, bestDistance = Infinity, middle = window.innerHeight / 2;
		document.querySelectorAll(".scroll").forEach(function (box) {
			if (box.scrollWidth <= box.clientWidth) return;
			var r = box.getBoundingClientRect();
			if (r.bottom < 0 || r.top > window.innerHeight) return;
			var d = middle < r.top ? r.top - middle : middle > r.bottom ? middle - r.bottom : 0;
			if (d < bestDistance) { best = box; bestDistance = d; }
		});
		return best;
	}

	document.addEventListener("keydown", function (e) {
		if (e.ctrlKey || e.metaKey || e.altKey) return;
		var t = e.target;
		if (t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))) return;
		var dx = 0, dy = 0;
		switch (e.key) {
			case "h": case "ArrowLeft": dx = -STEP_X; break;
			case "l": case "ArrowRight": dx = STEP_X; break;
			case "j": dy = STEP_Y; break;
			case "k": dy = -STEP_Y; break;
			default: return;
		}
		if (dx) {
			var box = wideTable();
			if (!box) return;
			box.scrollBy({ left: dx, behavior: "smooth" });
		} else {
			window.scrollBy({ top: dy, behavior: "smooth" });
		}
		e.preventDefault();
	});
})();

(function () {

	function number(text) {
		var t = text.replace(/,/g, "");
		var m = t.match(/-?\d+(\.\d+)?/);
		if (!m) return null;
		var extra = t.slice(m.index + m[0].length).match(/\+\s*(\d+)/);
		var official = parseFloat(m[0]);
		return extra ? official + parseInt(extra[1], 10) + official / 1000 : official + official / 1000;
	}

	function leafHeadings(thead) {
		var grid = [], leaves = [];
		Array.prototype.forEach.call(thead.rows, function (row, r) {
			grid[r] = grid[r] || [];
			var c = 0;
			Array.prototype.forEach.call(row.cells, function (cell) {
				while (grid[r][c]) c++;
				var rs = cell.rowSpan || 1, cs = cell.colSpan || 1;
				for (var i = 0; i < rs; i++) for (var j = 0; j < cs; j++) {
					grid[r + i] = grid[r + i] || [];
					grid[r + i][c + j] = cell;
				}
				if (cs === 1 && r + rs === thead.rows.length) leaves.push([cell, c]);
				c += cs;
			});
		});
		return leaves;
	}

	function hiddenRow(table, tr) {
		return tr.classList.contains("filtered") || tr.classList.contains("off-origin") || tr.classList.contains("off-honor") || (table.classList.contains("rows-collapsed") && tr.classList.contains("more-row"));
	}
	function renumber(table) {
		var k = 0;
		Array.prototype.forEach.call(table.tBodies[0].rows, function (tr) {
			var n = tr.querySelector("td.rank .n");
			if (!n || tr.classList.contains("total") || hiddenRow(table, tr)) return;
			n.textContent = ++k;
		});
	}

	function sortBy(table, column, cell) {
		var body = table.tBodies[0];
		var rows = Array.prototype.filter.call(body.rows, function (tr) { return !tr.classList.contains("total"); });
		var totals = Array.prototype.filter.call(body.rows, function (tr) { return tr.classList.contains("total"); });
		var values = rows.map(function (tr) {
			var td = tr.cells[column], text = td ? (td.dataset.sort || td.textContent).trim() : "";

			if (td && td.hasAttribute("data-last")) text = "";
			return { tr: tr, text: text, num: number(text) };
		});
		var numeric = values.filter(function (v) { return v.text && v.text !== "–"; }).every(function (v) { return v.num !== null; });
		var previous = cell.getAttribute("aria-sort");
		var order = previous ? (previous === "descending" ? "ascending" : "descending") : (numeric && !cell.hasAttribute("data-asc") ? "descending" : "ascending");
		var sign = order === "ascending" ? 1 : -1;
		values.sort(function (a, b) {
			var ea = !a.text || a.text === "–", eb = !b.text || b.text === "–";
			if (ea !== eb) return ea ? 1 : -1;
			if (numeric) return sign * ((a.num || 0) - (b.num || 0));
			return sign * a.text.localeCompare(b.text);
		});
		table.querySelectorAll("th[aria-sort]").forEach(function (th) { th.removeAttribute("aria-sort"); });
		cell.setAttribute("aria-sort", order);
		values.forEach(function (v) { body.appendChild(v.tr); });
		totals.forEach(function (tr) { body.appendChild(tr); });
		renumber(table);
		podium(table, numeric && !cell.hasAttribute("data-nocup") ? column : null, order === "ascending");
		if (table.paginate) table.paginate(0, false);
	}

	var CUP = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 3h10v2h3v3a4 4 0 0 1-4 4h-.3A5 5 0 0 1 13 14.9V18h3v2H8v-2h3v-3.1A5 5 0 0 1 8.3 12H8a4 4 0 0 1-4-4V5h3V3zm0 4H6v1a2 2 0 0 0 1 1.7V7zm10 0v2.7A2 2 0 0 0 18 8V7h-1z"/></svg>';
	var PLACES = ["gold", "silver", "bronze"];
	function podium(table, column, ascending) {
		if (!table.classList.contains("podium")) return;
		table.lastPodium = [column, ascending];
		var rows = Array.prototype.filter.call(table.tBodies[0].rows, function (tr) { return !tr.classList.contains("total"); });
		var place = -1, last = null, k = -1;
		rows.forEach(function (tr) {
			var slot = tr.querySelector(".cup");
			if (!slot) return;
			if (hiddenRow(table, tr)) { slot.className = "cup"; slot.innerHTML = ""; slot.removeAttribute("title"); return; }
			k += 1;
			var cell = column === undefined || column === null ? null : tr.cells[column];
			var key = column === undefined ? k : !cell || cell.hasAttribute("data-last") ? null : number(cell.textContent);

			var nothing = column !== undefined && key === 0 && !ascending;
			if (key === null && column !== undefined) { place = 99; }
			else if (!nothing && (place < 0 || key !== last)) { place += 1; }
			if (!nothing) last = key;
			slot.className = "cup";
			slot.innerHTML = "";
			slot.removeAttribute("title");
			if (place >= 0 && place < 3 && !nothing) {
				slot.classList.add(PLACES[place]);
				slot.innerHTML = CUP;
				slot.title = "#" + (place + 1);
			}
		});
	}

	document.querySelectorAll("table.podium").forEach(function (table) {
		var start = leafHeadings(table.tHead).filter(function (pair) { return pair[0].hasAttribute("data-podium"); })[0];
		podium(table, start ? start[1] : undefined);
	});

	function weakOf(m, p) { return -((m.n || [0, 0, 0, 0])[p]); }
	function penOf(m, p, cats) {
		var rec = 0;
		cats.forEach(function (c) { if (c !== "none") rec += ((m.p || {})[c] || [0, 0, 0, 0])[p]; });
		return -(weakOf(m, p) + 1) / (rec + 1);
	}
	document.querySelectorAll(".period-view").forEach(function (pv) {
		var id = pv.dataset.for, t = document.getElementById(id), cv = document.querySelector('.cat-view[data-for="' + id + '"]');
		if (!cv) return;
		var h = t && t.tHead.querySelector("th.period");
		var col = t && leafHeadings(t.tHead).filter(function (x) { return x[0].hasAttribute("data-podium"); })[0];
		var pb = pv.querySelectorAll("button"), cb = cv.querySelectorAll("button");
		var wv = document.querySelector('.weight-view[data-for="' + id + '"]'), wb = wv ? wv.querySelectorAll("button[data-w]") : [];
		function apply() {
			var p = 3, from = 0, cats = [];
			pb.forEach(function (b) { if (b.getAttribute("aria-pressed") === "true") { p = +b.dataset.p; from = +b.dataset.from; if (h) h.textContent = b.textContent; } });
			cb.forEach(function (b) { if (b.getAttribute("aria-pressed") === "true") cats.push(b.dataset.c); });
			var lcats = cats;
			var sk = "s";
			wb.forEach(function (b) { if (b.getAttribute("aria-pressed") === "true") { sk = b.dataset.w; if (col) { col[0].textContent = b.textContent; col[0].title = b.title; } } });
			document.querySelectorAll("ol.papers > li[data-year]").forEach(function (li) {
				li.hidden = +li.dataset.year < from || lcats.indexOf(li.dataset.group) < 0;
			});
			document.querySelectorAll("ol.papers[data-page-size]").forEach(function (ol) { if (ol.repage) ol.repage(); });
			if (!t) return;
			t.querySelectorAll("td[data-m]").forEach(function (td) {
				var all = JSON.parse(td.dataset.m), v = 0;
				if (td.dataset.k === "s" && sk === "n") v = penOf(all, p, cats);
				else { var m = all[td.dataset.k === "s" ? (sk === "z" ? "w" : sk) : td.dataset.k]; cats.forEach(function (c) { v += (m[c] || [0, 0, 0, 0])[p]; }); }
				if (td.dataset.k === "s") { td.textContent = v.toFixed(2); td.dataset.sort = (v + 1e6).toFixed(4); td.classList.toggle("neg", v < 0); }
				else { td.textContent = v; td.parentNode.classList.toggle("more-row", v === 0); }
			});
			if (sk === "n") t.querySelectorAll('td[data-k="s"]').forEach(function (td) { var m = JSON.parse(td.dataset.m); td.parentNode.classList.toggle("more-row", weakOf(m, p) === 0 && penOf(m, p, cats) === -1); });
			var pop = t.hasAttribute("data-pop") && window.POP ? window.POP.map(function (a) {
				var r = 0; cats.forEach(function (c) { r += (a.w[c] || [0, 0, 0, 0])[p]; });
				return { r: r, k: -penOf(a, p, cats) };
			}) : null;
			var zmap = function () {
				var keep = Array.prototype.filter.call(t.tBodies[0].rows, function (tr) {
					return tr.querySelector('td[data-k="s"]') && !tr.classList.contains("filtered") && !tr.classList.contains("off-origin") && !tr.classList.contains("off-honor");
				}).map(function (tr) {
					var a = JSON.parse(tr.querySelector('td[data-k="s"]').dataset.m), r = 0, np = 0;
					cats.forEach(function (c) { r += (a.w[c] || [0, 0, 0, 0])[p]; np += (a.p[c] || [0, 0, 0, 0])[p]; });
					return { tr: tr, r: r, k: -penOf(a, p, cats), np: np, wk: weakOf(a, p) };
				});
				var ref = pop || keep, den = Math.max(1, ref.length - 1), rs = ref.map(function (x) { return x.r; }), ks = ref.map(function (x) { return x.k; });
				var below = function (xs, v) { var c = 0; xs.forEach(function (y) { if (y < v - 1e-12) c++; }); return c; };
				var out = new Map();
				keep.forEach(function (x) { x.v = Math.min(1, below(rs, x.r) / den) - Math.min(1, below(ks, x.k) / den); out.set(x.tr, x); });
				return out;
			};
			var zm = zmap();
			if (sk === "z") {
				zm.forEach(function (x) {
					var v = x.v, td = x.tr.querySelector('td[data-k="s"]');
					td.textContent = (100 * v).toFixed(1); td.dataset.sort = (v + 1e6).toFixed(9); td.classList.toggle("neg", v < 0);
					x.tr.classList.toggle("more-row", x.np === 0 && x.wk === 0);
				});
			}
			var mb = document.querySelector('button.more-rows[aria-controls="' + t.id + '"]');
			if (mb) {
				var nz = t.querySelectorAll("tbody tr.more-row:not(.off-origin)").length;
				mb.dataset.n = nz;
				mb.hidden = nz === 0;
				mb.textContent = (t.classList.contains("rows-collapsed") ? mb.dataset.show : mb.dataset.hide).replace("{n}", nz);
			}
			var rows = Array.prototype.filter.call(t.tBodies[0].rows, function (tr) { return !hiddenRow(t, tr); });
			var val = function (tr, key) {
				var td = tr.querySelector('td[data-k="s"]'), m = td ? JSON.parse(td.dataset.m)[key] : null, v = 0;
				if (key === "n") return td ? penOf(JSON.parse(td.dataset.m), p, cats) : 0;
				if (key === "z") { m = td ? JSON.parse(td.dataset.m).w : null; }
				if (m) cats.forEach(function (c) { v += (m[c] || [0, 0, 0, 0])[p]; });
				return v;
			};
			var base = rows.map(function (tr) { var x = zm.get(tr); return x ? x.v : 0; });
			var cur = rows.map(function (tr) { var v = val(tr, sk); return sk === "n" ? -v : v; });
			var rankIn = function (xs, x) { return 1 + xs.filter(function (y) { return y > x + 1e-9; }).length; };
			Array.prototype.forEach.call(t.tBodies[0].rows, function (tr) {
				var cell = tr.querySelector("td.rank"), old = cell && cell.querySelector(".move");
				if (old) old.remove();
			});
			if (sk !== "z" && wv) {
				rows.forEach(function (tr, i) {
					var d = rankIn(base, base[i]) - rankIn(cur, cur[i]), cell = tr.querySelector("td.rank");
					if (!d || !cell) return;
					var s = document.createElement("span");
					s.className = "move " + (d > 0 ? "up" : "down");
					s.textContent = (d > 0 ? "\u25B2" : "\u25BC") + Math.abs(d);
					s.title = Math.abs(d) === 1 ? (d > 0 ? wv.dataset.up1 : wv.dataset.down1) : (d > 0 ? wv.dataset.up : wv.dataset.down).replace("{n}", Math.abs(d));
					cell.appendChild(s);
				});
			}
			t.querySelectorAll("th[aria-sort]").forEach(function (th) { th.removeAttribute("aria-sort"); });
			if (col) { col[0].toggleAttribute("data-asc", sk === "n"); sortBy(t, col[1], col[0]); }
			var ranked = Array.prototype.filter.call(t.tBodies[0].rows, function (tr) {
				return !tr.classList.contains("total") && !tr.classList.contains("filtered") && !tr.classList.contains("off-origin") && !tr.classList.contains("off-honor");
			}).map(function (tr) { var td = tr.querySelector('td[data-k="s"]'); return { tr: tr, v: td ? parseFloat(td.dataset.sort || "1000000") - 1e6 : 0 }; });
			ranked.forEach(function (x) {
				var n = x.tr.querySelector("td.rank .n");
				if (n) n.textContent = 1 + ranked.filter(function (y) { return sk === "n" ? y.v < x.v - 1e-9 : y.v > x.v + 1e-9; }).length;
			});
			if (window.measurePins) window.measurePins();
			if (window.drawPies) window.drawPies(t, function (tr) { return val(tr, sk === "z" || sk === "n" ? "w" : sk); });
			document.querySelectorAll('table.top10[data-for="' + t.id + '"]').forEach(function (tt) {
				var c = tt.dataset.cat, list = [];
				Array.prototype.forEach.call(t.tBodies[0].rows, function (tr) {
					var td = tr.querySelector('td[data-k="s"]');
					if (!td || tr.classList.contains("off-honor")) return;
					var m = JSON.parse(td.dataset.m), n = (m.p[c] || [0, 0, 0, 0])[p];
					if (c === "none") { if (weakOf(m, p) > 0) list.push({ tr: tr, s: penOf(m, p, cats), n: n }); return; }
					if (n) list.push({ tr: tr, s: (m[sk === "n" || sk === "z" ? "w" : sk][c] || [0, 0, 0, 0])[p], n: n });
				});
				list.sort(function (x, y) { return c === "none" ? x.s - y.s : y.s - x.s; });
				tt.tBodies[0].innerHTML = list.slice(0, 5).map(function (x, i) {
					var a = x.tr.cells[1].querySelector("a"), of = x.tr.cells[1].querySelector(".origin-flag");
					return "<tr><td>" + (i + 1) + '</td><td class="l">' + (of ? of.outerHTML + " " : "") + (a ? a.outerHTML : "") + '</td><td class="l">' + x.tr.cells[2].innerHTML +
						'</td><td class="total good' + (x.s < 0 ? " neg" : "") + '">' + x.s.toFixed(2) + "</td><td>" + x.n + "</td></tr>";
				}).join("");
			});
			document.querySelectorAll('table.agg[data-for="' + t.id + '"]').forEach(function (at) {
				var ref = pop || [], den = Math.max(1, ref.length - 1), sum = {};
				var below = function (key, v) { var c = 0; ref.forEach(function (y) { if (y[key] < v - 1e-12) c++; }); return c; };
				Array.prototype.forEach.call(t.tBodies[0].rows, function (tr) {
					var td = tr.querySelector('td[data-k="s"]');
					if (!td || tr.classList.contains("honor")) return;
					var m = JSON.parse(td.dataset.m), o = tr.dataset.country, x = sum[o] || (sum[o] = { z: 0, w: 0, s: 0, n: 0, c: 0 }), r = 0, pl = 0, k = penOf(m, p, cats);
					cats.forEach(function (c) { r += (m.w[c] || [0, 0, 0, 0])[p]; pl += (m.s[c] || [0, 0, 0, 0])[p]; });
					x.w += r; x.s += pl; x.n += k; x.c += 1;
					x.z += 100 * (Math.min(1, below("r", r) / den) - Math.min(1, below("k", -k) / den));
				});
				Array.prototype.forEach.call(at.tBodies[0].rows, function (row) {
					var x = sum[row.dataset.country] || { z: 0, w: 0, s: 0, n: 0, c: 0 }, ab = document.querySelector('.agg-view[data-for="' + at.id + '"] button[aria-pressed="true"]'), avg = ab && ab.dataset.a === "avg";
					row.querySelectorAll("td[data-agg]").forEach(function (c) {
						var k = c.dataset.agg, v = avg ? (x.c ? x[k] / x.c : 0) : x[k];
						c.textContent = k === "z" ? (pop ? v.toFixed(1) : "\u2013") : v.toFixed(2);
						c.classList.toggle("neg", v < 0);
					});
				});
				Array.prototype.slice.call(at.tBodies[0].rows).map(function (row) { var c = row.querySelector('td[data-agg="z"]'), w = row.querySelector('td[data-agg="w"]'); return { row: row, z: parseFloat(c.textContent) || 0, w: parseFloat(w.textContent) || 0 }; })
					.sort(function (a, b) { return b.z - a.z || b.w - a.w; }).forEach(function (x) { at.tBodies[0].appendChild(x.row); });
			});
			document.querySelectorAll('.top-period[data-for="' + t.id + '"]').forEach(function (e) { if (h) e.textContent = h.textContent; });
		}
		pb.forEach(function (b) {
			b.addEventListener("click", function () { pb.forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); }); apply(); });
		});

		wb.forEach(function (b) {
			b.addEventListener("click", function () { wb.forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); }); apply(); });
		});
		cb.forEach(function (b) {
			b.addEventListener("click", function () {
				var on = b.getAttribute("aria-pressed") !== "true";
				if (!on && Array.prototype.filter.call(cb, function (x) { return x.getAttribute("aria-pressed") === "true"; }).length === 1) return;
				b.setAttribute("aria-pressed", String(on));
				apply();
			});
		});
		setTimeout(apply, 0);
		document.addEventListener("pop-ready", apply);
	});
	if (document.body.dataset.pop && document.querySelector("table[data-pop]")) {
		fetch(document.body.dataset.pop).then(function (r) { return r.json(); }).then(function (d) { window.POP = d; document.dispatchEvent(new Event("pop-ready")); });
	}

	document.querySelectorAll("table[data-collapsible]").forEach(function (table) {
		var columns = leafHeadings(table.tHead).filter(function (pair) { return pair[0].hasAttribute("data-extra"); })
			.map(function (pair) { return pair[1]; });
		Array.prototype.forEach.call(table.tBodies[0].rows, function (tr) {
			columns.forEach(function (c) { if (tr.cells[c]) tr.cells[c].classList.add("xcol"); });
		});
		var button = (table.id && document.querySelector('button.more-columns[aria-controls="' + table.id + '"]'))
			|| document.querySelector("button.more-columns");
		if (!button) return;

		var show = (columns.length === 1 && button.dataset.showOne ? button.dataset.showOne : button.dataset.show)
			.replace("{n}", columns.length);

		var names = Array.prototype.map.call(table.tHead.rows[0].querySelectorAll("th[data-extra]"), function (th) {
			return th.textContent.replace(/\s+/g, " ").trim();
		}).filter(function (n) { return n; });
		button.textContent = show;
		if (names.length) button.title = button.dataset.names.replace("{names}", names.join(", "));
		button.addEventListener("click", function () {
			var hidden = table.classList.toggle("collapsed");
			button.textContent = hidden ? show : button.dataset.hide;
			button.setAttribute("aria-expanded", hidden ? "false" : "true");
			window.dispatchEvent(new Event("resize"));
		});
	});

	document.querySelectorAll("table[data-rows-collapsible]").forEach(function (table) {
		var button = table.id && document.querySelector('button.more-rows[aria-controls="' + table.id + '"]');
		if (!button) return;
		button.dataset.n = table.querySelectorAll("tbody tr.more-row").length;
		button.hidden = button.dataset.n === "0";
		button.textContent = button.dataset.show.replace("{n}", button.dataset.n);
		button.addEventListener("click", function () {
			var hidden = table.classList.toggle("rows-collapsed");
			button.textContent = (hidden ? button.dataset.show : button.dataset.hide).replace("{n}", button.dataset.n || "");
			button.setAttribute("aria-expanded", hidden ? "false" : "true");
			renumber(table);
			if (table.lastPodium) podium(table, table.lastPodium[0], table.lastPodium[1]);
			if (table.paginate) table.paginate(0, false);
			window.dispatchEvent(new Event("resize"));
		});
	});

	document.querySelectorAll("button.extra-toggle").forEach(function (b) {
		var table = document.getElementById(b.dataset.for);
		if (!table) return;
		b.addEventListener("click", function () {
			var on = b.getAttribute("aria-pressed") !== "true";
			b.setAttribute("aria-pressed", String(on));
			table.querySelectorAll('tr[data-extra="' + b.dataset.extra + '"]').forEach(function (tr) { tr.classList.toggle("off-honor", !on); });
			var pressed = document.querySelector('.period-view[data-for="' + table.id + '"] button[aria-pressed="true"]');
			if (pressed) pressed.click();
		});
	});

	document.querySelectorAll("button.honor-toggle").forEach(function (b) {
		var table = document.getElementById(b.dataset.for);
		if (!table) return;
		b.addEventListener("click", function () {
			var on = b.getAttribute("aria-pressed") !== "true";
			b.setAttribute("aria-pressed", String(on));
			table.querySelectorAll("tr.honor").forEach(function (tr) { tr.classList.toggle("off-honor", !on); });
			table.classList.toggle("intl-on", on);
			document.querySelectorAll('table.top10[data-for="' + table.id + '"]').forEach(function (tt) { tt.classList.toggle("intl-on", on); });
			var pressed = document.querySelector('.period-view[data-for="' + table.id + '"] button[aria-pressed="true"]');
			if (pressed) pressed.click();
		});
	});

	document.querySelectorAll("input[data-search-for]").forEach(function (input) {
		var table = document.getElementById(input.dataset.searchFor);
		if (!table) return;
		input.addEventListener("input", function () {
			var q = input.value.toLowerCase().trim().replace(/\s+/g, " "), tight = q.replace(/ /g, "");
			Array.prototype.forEach.call(table.tBodies[0].rows, function (tr) {
				var name = tr.dataset.name || "";
				tr.classList.toggle("off-search", !!q && name.indexOf(q) < 0 && name.replace(/ /g, "").indexOf(tight) < 0);
			});
			table.classList.toggle("searching", !!q);
			if (table.paginate) table.paginate(0, false);
		});
	});

	document.querySelectorAll("table[data-page-size]").forEach(function (table) {
		var size = parseInt(table.dataset.pageSize, 10), body = table.tBodies[0];
		var nav = table.id && document.querySelector('nav.pager[aria-controls="' + table.id + '"]');
		if (!size || !nav) return;
		function rows() { return Array.prototype.filter.call(body.rows, function (tr) { tr.classList.remove("off-page"); return !tr.classList.contains("total") && !tr.classList.contains("flt") && !tr.classList.contains("off-search") && !hiddenRow(table, tr); }); }
		function link(label, page, current, disabled) {
			var b = document.createElement("button");
			b.type = "button";
			b.textContent = label;
			if (current) b.setAttribute("aria-current", "page");
			if (disabled) b.disabled = true;
			b.addEventListener("click", function () { show(page, true, label); });
			return b;
		}
		function show(page, keep, label) {
			var before = keep ? nav.getBoundingClientRect().top : 0;
			var all = rows(), pages = Math.max(1, Math.ceil(all.length / size));
			page = Math.max(0, Math.min(page, pages - 1));
			all.forEach(function (tr, k) { tr.classList.toggle("off-page", Math.floor(k / size) !== page); });
			nav.innerHTML = "";
			nav.hidden = pages < 2;
			nav.appendChild(link(nav.dataset.prev, page - 1, false, page === 0));
			for (var p = 0; p < pages; p++) nav.appendChild(link(String(p + 1), p, p === page, false));
			nav.appendChild(link(nav.dataset.next, page + 1, false, page === pages - 1));
			window.dispatchEvent(new Event("resize"));
			if (keep) {
				window.scrollBy(0, nav.getBoundingClientRect().top - before);
				requestAnimationFrame(function () { window.scrollBy(0, nav.getBoundingClientRect().top - before); });
				var again = Array.prototype.find.call(nav.querySelectorAll("button"), function (b) { return b.textContent === label && !b.disabled; })
					|| nav.querySelector('[aria-current="page"]');
				if (again) again.focus({ preventScroll: true });
			}
		}
		table.paginate = show;
		var target = location.hash ? document.getElementById(decodeURIComponent(location.hash.slice(1))) : null;
		var index = target ? rows().indexOf(target) : -1;
		show(index > 0 ? Math.floor(index / size) : 0, false);
		if (index >= 0) target.scrollIntoView({ block: "center" });
	});

	document.querySelectorAll(".aw-view").forEach(function (v) {
		var t = document.getElementById(v.dataset.for);
		var rs = function () { return Array.prototype.slice.call(t.tBodies ? t.tBodies[0].rows : t.children); };
		var bs = Array.prototype.slice.call(v.querySelectorAll("button"));
		bs.forEach(function (b) {
			b.addEventListener("click", function () {
				var a = b.dataset.a === "1";
				bs.forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
				rs().forEach(function (tr) { tr.classList.toggle("flt", a && !tr.hasAttribute("data-aw")); });
				if (t.paginate) t.paginate(0, false);
			});
		});
	});

	document.querySelectorAll(".sort-view").forEach(function (v) {
		var t = document.getElementById(v.dataset.for);
		var bs = Array.prototype.slice.call(v.querySelectorAll("button"));
		bs.forEach(function (b) {
			b.addEventListener("click", function () {
				var k = b.dataset.s === "c" ? "c" : "d";
				bs.forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
				var l = Array.prototype.slice.call(t.children);
				l.forEach(function (e, i) { if (!e.dataset.i) e.dataset.i = i; });
				l.sort(function (x, y) {
					var d = k === "c" ? y.dataset.c - x.dataset.c : 0;
					return d || x.dataset.i - y.dataset.i;
				});
				l.forEach(function (e) { t.appendChild(e); });
			});
		});
	});

	document.querySelectorAll("table").forEach(function (table) {
		if (!table.tHead || !table.tBodies[0] || table.tBodies[0].rows.length < 3) return;
		leafHeadings(table.tHead).forEach(function (pair) {
			var cell = pair[0], column = pair[1];
			if (cell.hasAttribute("data-nosort")) return;
			cell.classList.add("sortable");
			cell.tabIndex = 0;
			cell.title = (cell.title ? cell.title + ". " : "") + "Click to sort";
			cell.addEventListener("click", function () { sortBy(table, column, cell); });
			cell.addEventListener("keydown", function (e) {
				if (e.key === "Enter" || e.key === " ") { e.preventDefault(); sortBy(table, column, cell); }
			});
		});
	});
})();

(function () {
	var links = Array.prototype.slice.call(document.querySelectorAll('.toc nav a[href^="#"]'));
	var items = links.map(function (a) { return { a: a, h: document.getElementById(decodeURIComponent(a.hash.slice(1))) }; })
		.filter(function (i) { return i.h; });
	if (!items.length) return;
	function mark() {
		var line = 100, current = items[0];
		items.forEach(function (i) { if (i.h.getBoundingClientRect().top <= line) current = i; });
		if (window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 2) current = items[items.length - 1];
		items.forEach(function (i) {
			var on = i === current;
			i.a.classList.toggle("current", on);
			if (on) i.a.setAttribute("aria-current", "location"); else i.a.removeAttribute("aria-current");
		});
	}
	window.addEventListener("scroll", mark, { passive: true });
	window.addEventListener("resize", mark);
	mark();
})();

(function () {
	var button = document.querySelector("nav .theme");
	if (!button) return;
	var root = document.documentElement;
	var media = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;
	function current() { return root.dataset.theme || (media && media.matches ? "dark" : "light"); }
	function show() { button.textContent = current() === "dark" ? "☀️" : "🌙"; }
	button.addEventListener("click", function () {
		var next = current() === "dark" ? "light" : "dark";
		root.dataset.theme = next;
		try { localStorage.setItem("theme", next); } catch (e) {}
		show();
	});
	if (media && media.addEventListener) media.addEventListener("change", show);
	show();
})();

(function () {
	function measure() {
		document.querySelectorAll(".scroll.pinned").forEach(function (box) {
			box.classList.add("measured");
			var first = box.querySelector("thead th.pin0") || box.querySelector("td.pin0");
			box.style.setProperty("--pin0w", (first ? first.getBoundingClientRect().width : 0) + "px");
			var cell = box.querySelector("thead th.pin1") || box.querySelector("td.pin1");
			if (cell) box.style.setProperty("--pin1w", cell.getBoundingClientRect().width + "px");
		});
	}
	measure();
	window.measurePins = measure;
	window.addEventListener("resize", measure);
	if (document.fonts && document.fonts.ready) document.fonts.ready.then(measure);
})();

(function () {
	var strip = document.querySelector("nav .links"), current = strip && strip.querySelector("a.current");
	if (strip && current && strip.scrollWidth > strip.clientWidth) {
		strip.scrollLeft = Math.max(0, current.offsetLeft - strip.offsetLeft - 16);
	}
})();

(function () {
	var legend = document.querySelector(".legend-box"), card = legend && legend.querySelector(".group-card");
	if (card) document.body.appendChild(card);
	document.querySelectorAll("svg.net").forEach(function (svg) {
		var pinned = null, infoEl = document.getElementById("group-info");
		var info = infoEl ? JSON.parse(infoEl.textContent) : {};
		function esc(t) { var d = document.createElement("div"); d.textContent = t; return d.innerHTML; }
		function place(x, y) {
			var w = card.offsetWidth, h = card.offsetHeight, gap = 16;
			var left = x + gap + w > window.innerWidth - 8 ? x - gap - w : x + gap;
			var top = y + gap + h > window.innerHeight - 8 ? y - gap - h : y + gap;
			card.style.left = Math.max(8, left) + "px";
			card.style.top = Math.max(8, top) + "px";
		}
		function placeBy(el) { var r = el.getBoundingClientRect(); place(r.right, r.top + r.height / 2); }
		function showCard(slug, person) {
			if (!card) return;
			var g = info[slug], html = "";
			if (person) {
				var d = person.dataset;
				html += "<p class=\"card-person\">" + esc(d.name) + "</p><p class=\"note\">" + d.papers + " counted paper" +
					(d.papers === "1" ? "" : "s") + ", " + d.degree + " co-author" + (d.degree === "1" ? "" : "s") + " on the list</p>";
			}
			if (g) {
				html += "<p class=\"card-name\">" + esc(g.name) + "</p>";
				html += "<p class=\"note\">" + g.researchers + " researcher" + (g.researchers === 1 ? "" : "s") + " on the list, " +
					g.papers + " counted paper" + (g.papers === 1 ? "" : "s") + "</p>";
			}
			if (!html) { card.hidden = true; return; }
			card.innerHTML = html;
			card.hidden = false;
		}
		function nodeEl(id) { return svg.querySelector('.node[data-id="' + id + '"]'); }
		function restore() {
			if (off()) return;
			var n = pinned && nodeEl(pinned);
			if (n) { focus(pinned); showCard(n.dataset.group, n); placeBy(n.querySelector(".shape")); }
			else { clear(); if (card) card.hidden = true; }
		}
		window.addEventListener("scroll", function () { if (card && !card.hidden) restore(); }, { passive: true });
		svg.pin = function (id) { pinned = id; restore(); };
		function clear() {
			svg.classList.remove("focus");
			svg.querySelectorAll(".hl").forEach(function (el) { el.classList.remove("hl"); });
			if (legend) {
				legend.classList.remove("focus");
				legend.querySelectorAll(".hl").forEach(function (el) { el.classList.remove("hl"); });
			}
		}

		function lightLegend() {
			if (!legend) return;
			legend.classList.add("focus");
			svg.querySelectorAll(".node.hl").forEach(function (n) {
				legend.querySelectorAll(".graph-legend:not([hidden]) li[data-color]").forEach(function (li) {
					if (li.dataset.color === n.dataset.color) li.classList.add("hl");
				});
			});
		}
		function off() { var f = svg.closest("figure"); return f && f.hidden; }
		function focus(id) {
			if (off()) return;
			clear();
			svg.classList.add("focus");
			svg.querySelectorAll('.node[data-id="' + id + '"]').forEach(function (n) { n.classList.add("hl"); });
			svg.querySelectorAll(".edge, .ew").forEach(function (e) {
				var other = e.dataset.a === id ? e.dataset.b : e.dataset.b === id ? e.dataset.a : null;
				if (other === null) return;
				e.classList.add("hl");
				svg.querySelectorAll('.node[data-id="' + other + '"]').forEach(function (n) { n.classList.add("hl"); });
			});
			lightLegend();
		}
		function focusGroup(color) {
			if (off()) return;
			clear();
			svg.classList.add("focus");
			var ids = {};
			svg.querySelectorAll(".node").forEach(function (n) {
				if (n.dataset.color === color) { ids[n.dataset.id] = true; n.classList.add("hl"); }
			});
			svg.querySelectorAll(".edge, .ew").forEach(function (e) {
				var other = ids[e.dataset.a] ? e.dataset.b : ids[e.dataset.b] ? e.dataset.a : null;
				if (other === null) return;
				e.classList.add("hl");
				svg.querySelectorAll('.node[data-id="' + other + '"]').forEach(function (n) { n.classList.add("hl"); });
			});
			lightLegend();
		}
		svg.querySelectorAll(".node").forEach(function (n) {
			n.addEventListener("mouseenter", function (e) { focus(n.dataset.id); showCard(n.dataset.group, n); place(e.clientX, e.clientY); });
			n.addEventListener("mousemove", function (e) { if (card && !card.hidden) place(e.clientX, e.clientY); });
			n.addEventListener("focus", function () { focus(n.dataset.id); showCard(n.dataset.group, n); placeBy(n.querySelector(".shape")); });
			n.addEventListener("mouseleave", restore);
			n.addEventListener("blur", restore);
		});
		if (legend) {
			legend.querySelectorAll("li[data-color]").forEach(function (li) {
				li.addEventListener("mouseenter", function (e) { focusGroup(li.dataset.color); showCard(li.dataset.group); if (card && !card.hidden) place(e.clientX, e.clientY); });
				li.addEventListener("mousemove", function (e) { if (card && !card.hidden) place(e.clientX, e.clientY); });
				li.addEventListener("focusin", function () { focusGroup(li.dataset.color); showCard(li.dataset.group); if (card && !card.hidden) placeBy(li); });
				li.addEventListener("mouseleave", restore);
				li.addEventListener("focusout", restore);
			});
		}
	});
})();

(function () {
	document.querySelectorAll("svg.net").forEach(function (svg) {
		var base = svg.viewBox.baseVal, X0 = base.x, Y0 = base.y, W = base.width, H = base.height;
		var v = { x: X0, y: Y0, w: W, h: H }, MAX = 6;
		function zoomed() { return v.w < W - 0.5; }
		function apply() {
			svg.setAttribute("viewBox", v.x + " " + v.y + " " + v.w + " " + v.h);
			svg.classList.toggle("zoomed", zoomed());
		}
		function clamp() {
			v.w = Math.min(W, Math.max(W / MAX, v.w));
			v.h = v.w * H / W;
			v.x = Math.min(X0 + W - v.w, Math.max(X0, v.x));
			v.y = Math.min(Y0 + H - v.h, Math.max(Y0, v.y));
		}
		function toSvg(cx, cy) {
			var p = svg.createSVGPoint();
			p.x = cx; p.y = cy;
			return p.matrixTransform(svg.getScreenCTM().inverse());
		}
		function zoom(factor, cx, cy) {
			var c = cx === undefined ? { x: v.x + v.w / 2, y: v.y + v.h / 2 } : toSvg(cx, cy);
			var w = Math.min(W, Math.max(W / MAX, v.w / factor)), k = w / v.w;
			v.x = c.x - (c.x - v.x) * k;
			v.y = c.y - (c.y - v.y) * k;
			v.w = w;
			clamp();
			apply();
		}
		function reset() { v = { x: X0, y: Y0, w: W, h: H }; apply(); }
		svg.zoomReset = reset;

		svg.addEventListener("wheel", function (e) {
			if (!(e.ctrlKey || e.metaKey)) return;
			e.preventDefault();
			zoom(Math.exp(-e.deltaY * 0.0025), e.clientX, e.clientY);
		}, { passive: false });

		var start = null, moved = false;
		svg.addEventListener("pointerdown", function (e) {
			if (e.button !== 0) return;
			start = { x: e.clientX, y: e.clientY, vx: v.x, vy: v.y, id: e.pointerId };
			moved = false;
		});
		svg.addEventListener("pointermove", function (e) {
			if (!start) return;
			var dx = e.clientX - start.x, dy = e.clientY - start.y;
			if (!moved) {
				if (!zoomed() || Math.sqrt(dx * dx + dy * dy) < 4) return;
				moved = true;
				svg.setPointerCapture(start.id);
				svg.classList.add("panning");
			}
			var s = v.w / svg.getBoundingClientRect().width;
			v.x = start.vx - dx * s;
			v.y = start.vy - dy * s;
			clamp();
			apply();
		});
		function end() {
			if (start && moved && svg.hasPointerCapture(start.id)) svg.releasePointerCapture(start.id);
			start = null;
			svg.classList.remove("panning");
		}
		svg.addEventListener("pointerup", end);
		svg.addEventListener("pointercancel", end);
		svg.addEventListener("click", function (e) {
			if (moved) { e.preventDefault(); e.stopPropagation(); moved = false; }
		}, true);
		svg.addEventListener("dragstart", function (e) { e.preventDefault(); });

		var tools = svg.closest(".toc-body") && svg.closest(".toc-body").querySelector(".zoom-tools");
		if (!tools) return;
		tools.hidden = false;
		function on() { return !svg.closest("figure").hidden; }
		tools.querySelector("[data-zoom=in]").addEventListener("click", function () { if (on()) zoom(1.5); });
		tools.querySelector("[data-zoom=out]").addEventListener("click", function () { if (on()) zoom(1 / 1.5); });
		tools.querySelector("[data-zoom=reset]").addEventListener("click", function () { if (on()) reset(); });
	});
})();

(function () {
	var input = document.querySelector(".graph-search input"), svgs = document.querySelectorAll("svg.net");
	if (!input || !svgs.length || !svgs[0].pin) return;
	var svg = document.querySelector("figure.graph:not([hidden]) svg.net") || svgs[0];
	var views = document.querySelectorAll(".graph-view button");
	views.forEach(function (b) {
		b.addEventListener("click", function () {
			document.querySelectorAll("figure.graph[data-view], .graph-legend[data-view]").forEach(function (f) { f.hidden = f.dataset.view !== b.dataset.view; });
			views.forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
			svg.pin(null);
			svg = document.querySelector('figure.graph[data-view="' + b.dataset.view + '"] svg.net');
			nodes = list();
			if (input.value) go();
		});
	});
	var box = input.closest(".graph-search"), status = box.querySelector(".search-status");
	box.hidden = false;
	function fold(t) { return t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim(); }
	function list() { return Array.prototype.map.call(svg.querySelectorAll(".node"), function (n) { return { el: n, key: fold(n.dataset.name || "") }; }); }
	var nodes = list();
	function find(q) {
		var k = fold(q);
		if (!k) return null;
		var exact = nodes.filter(function (n) { return n.key === k; })[0];
		return exact || nodes.filter(function (n) { return n.key.indexOf(k) >= 0; })[0] || null;
	}
	function go() {
		var q = input.value;
		if (!fold(q)) { svg.pin(null); status.textContent = ""; return; }
		var hit = find(q);
		if (!hit) { svg.pin(null); status.textContent = "No researcher on the graph matches \u201c" + q + "\u201d."; return; }
		if (svg.zoomReset) svg.zoomReset();
		svg.pin(hit.el.dataset.id);
		status.textContent = hit.el.dataset.name;
		var r = hit.el.querySelector(".shape").getBoundingClientRect(), fig = svg.closest("figure");
		window.scrollTo({ top: window.scrollY + r.top + r.height / 2 - window.innerHeight / 2, behavior: "smooth" });
		if (fig && fig.scrollWidth > fig.clientWidth) fig.scrollLeft += r.left + r.width / 2 - window.innerWidth / 2;
	}
	input.addEventListener("change", go);
	input.addEventListener("keydown", function (e) { if (e.key === "Enter") { e.preventDefault(); go(); } });
	input.addEventListener("input", function () { if (!input.value) go(); });
})();

(function () {
	document.querySelectorAll(".agg-view").forEach(function (v) {
		var bs = v.querySelectorAll("button"), at = document.getElementById(v.dataset.for);
		bs.forEach(function (b) {
			b.addEventListener("click", function () {
				bs.forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
				var pressed = at && document.querySelector('.period-view[data-for="' + at.dataset.for + '"] button[aria-pressed="true"]');
				if (pressed) pressed.click();
			});
		});
	});
	document.querySelectorAll(".origin-view").forEach(function (v) {
		var t = document.getElementById(v.dataset.for), bs = v.querySelectorAll("button");
		if (!t) return;
		bs.forEach(function (b) {
			b.addEventListener("click", function () {
				var all = document.querySelectorAll('.origin-view[data-for="' + v.dataset.for + '"] button'), c = b.dataset.c;
				if (c && b.getAttribute("aria-pressed") === "true") c = "";
				all.forEach(function (x) { x.setAttribute("aria-pressed", String(!!c && x === b)); });
				Array.prototype.forEach.call(t.tBodies[0].rows, function (tr) { tr.classList.toggle("off-origin", c ? tr.dataset.country !== c : !b.dataset.c && !!b.dataset.o && tr.dataset.origin !== b.dataset.o); });
				var on = document.querySelector('.weight-view[data-for="' + v.dataset.for + '"] button[aria-pressed="true"]');
				if (on) on.click();
				else { var th = t.tHead.querySelector("th[data-podium]"); if (th) { th.removeAttribute("aria-sort"); th.click(); } }
			});
		});
	});
})();

(function () {
	document.querySelectorAll("table.lab-picker").forEach(function (pick) {
		var t = document.getElementById(pick.dataset.for);
		if (!t) return;
		function on(key) {
			t.classList.add("lab-focus");
			Array.prototype.forEach.call(t.tBodies[0].rows, function (tr) { tr.classList.toggle("lab-hl", tr.dataset.lab === key); });
		}
		function off() { t.classList.remove("lab-focus"); }
		Array.prototype.forEach.call(pick.tBodies[0].rows, function (tr) {
			tr.addEventListener("mouseenter", function () { on(tr.dataset.lab); });
			tr.addEventListener("focus", function () { on(tr.dataset.lab); });
			tr.addEventListener("mouseleave", off);
			tr.addEventListener("blur", off);
		});
	});
})();

(function () {
	document.querySelectorAll("ol.papers[data-page-size]").forEach(function (ol) {
		var size = +ol.dataset.pageSize, items = Array.prototype.slice.call(ol.children), page = 0;
		var navs = document.querySelectorAll('nav.paper-pager[data-for="' + ol.id + '"]');
		function show() {
			var all = items;
			items = all.filter(function (li) { li.classList.remove("off-page"); return !li.hidden; });
			var pages = Math.max(1, Math.ceil(items.length / size));
			page = Math.min(page, pages - 1);
			items.forEach(function (li, i) { li.classList.toggle("off-page", Math.floor(i / size) !== page); });
			ol.start = page * size + 1;
			navs.forEach(function (nav) {
				nav.hidden = pages < 2;
				nav.innerHTML = "";
				for (var k = 0; k < pages; k++) {
					var b = document.createElement("button");
					b.type = "button";
					b.textContent = (k * size + 1) + "\u2013" + Math.min((k + 1) * size, items.length);
					if (k === page) b.setAttribute("aria-current", "page");
					(function (k) { b.addEventListener("click", function () { page = k; show(); ol.scrollIntoView({ block: "start" }); }); })(k);
					nav.appendChild(b);
				}
			});
			items = all;
		}
		ol.repage = function () { page = 0; show(); };
		show();
	});
})();

(function () {
	var NS = "http://www.w3.org/2000/svg";
	function el(name, attrs, text) {
		var e = document.createElementNS(NS, name);
		for (var k in attrs) e.setAttribute(k, attrs[k]);
		if (text !== undefined) e.textContent = text;
		return e;
	}
	window.drawPies = function (table, value) {
		document.querySelectorAll('figure[data-pie-for="' + table.id + '"]').forEach(function (fig) {
			var by = fig.dataset.pieBy, sums = {}, names = {};
			var labNames = {};
			document.querySelectorAll("#inst-labs tr[data-lab]").forEach(function (tr) { labNames[tr.dataset.lab] = tr.cells[0].textContent.trim(); });
			Array.prototype.forEach.call(table.tBodies[0].rows, function (tr) {
				if (tr.classList.contains("off-origin") || tr.dataset.extra) return;
				var v = value(tr);
				if (!(v > 0)) return;
				var key = by === "lab" ? (tr.dataset.lab || "") : tr.querySelector("td.pin1 a").getAttribute("href");
				sums[key] = (sums[key] || 0) + v;
				names[key] = by === "lab" ? (key ? (labNames[key] || key) : fig.dataset.nolab) : tr.querySelector("td.pin1 a").textContent.trim();
			});
			var rows = Object.keys(sums).map(function (k) { return [k, names[k], sums[k]]; }).sort(function (a, b) { return b[2] - a[2]; });
			if (rows.length > 8) {
				var rest = rows.slice(8).reduce(function (s, r) { return s + r[2]; }, 0);
				rows = rows.slice(0, 8).concat([["", fig.dataset.other, rest, true]]);
			}
			var total = rows.reduce(function (s, r) { return s + r[2]; }, 0);
			var old = fig.querySelector("svg");
			var svg = el("svg", { "class": "chart pie live", viewBox: "0 0 470 " + Math.max(210, 28 + rows.length * 24), role: "img", "aria-label": fig.querySelector("figcaption").textContent });
			var cx = 100, cy = 105, r = 95, a0 = 0;
			if (!total) svg.appendChild(el("text", { x: 20, y: 40 }, "\u2013"));
			rows.forEach(function (row, i) {
				var hue = row[3] || (by === "lab" && !row[0]) ? "hue0" : "hue" + (i % 8 + 1);
				var sweep = 2 * Math.PI * row[2] / total, a1 = a0 + sweep;
				var g = el("g", { "class": "pie-item " + hue });
				var share = Math.round(100 * row[2] / total);
				var tip = row[1] + ": " + row[2].toFixed(2) + " " + fig.dataset.unit + " (" + share + "%)";
				if (rows.length === 1) g.appendChild(el("circle", { "class": "slice", cx: cx, cy: cy, r: r }));
				else g.appendChild(el("path", { "class": "slice", d: "M" + cx + "," + cy + " L" + (cx + r * Math.sin(a0)).toFixed(1) + "," + (cy - r * Math.cos(a0)).toFixed(1) +
					" A" + r + "," + r + " 0 " + (sweep > Math.PI ? 1 : 0) + " 1 " + (cx + r * Math.sin(a1)).toFixed(1) + "," + (cy - r * Math.cos(a1)).toFixed(1) + " Z" }));
				g.appendChild(el("title", {}, tip));
				var y = 24 + i * 24;
				g.appendChild(el("rect", { "class": "slice", x: 215, y: y - 11, width: 12, height: 12 }));
				var tx = el("text", { "class": "pie-label", x: 233, y: y });
				tx.appendChild(document.createTextNode(row[1] + " "));
				tx.appendChild(el("tspan", { "class": "value" }, row[2].toFixed(2) + " (" + share + "%)"));
				g.appendChild(tx);
				svg.appendChild(g);
				a0 = a1;
			});
			if (old) old.replaceWith(svg); else fig.appendChild(svg);
		});
	};
})();
