/* Virtual Cemetery — Interactive Planning Wizards (Funeral Wishes & Estate Distribution) */
(function () {
  "use strict";

  function formatMoney(num) {
    const n = Number(num) || 0;
    return "$" + Math.round(n).toLocaleString("en-US");
  }

  function escapeHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function setupStepper(rootEl, onStepChange) {
    const buttons = Array.from(rootEl.querySelectorAll(".wizard-step-btn"));
    const panels = Array.from(rootEl.querySelectorAll(".wizard-panel"));
    let current = 0;

    function goTo(index) {
      if (index < 0 || index >= panels.length) return;
      current = index;
      panels.forEach((p, idx) => {
        p.hidden = idx !== current;
      });
      buttons.forEach((btn, idx) => {
        if (idx === current) {
          btn.setAttribute("aria-current", "step");
        } else {
          btn.removeAttribute("aria-current");
        }
        btn.classList.toggle("is-done", idx < current);
      });
      if (typeof onStepChange === "function") onStepChange(current);
      const heading = panels[current].querySelector("h2");
      if (heading) heading.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }

    buttons.forEach((btn, idx) => {
      btn.addEventListener("click", () => goTo(idx));
    });

    rootEl.addEventListener("click", (e) => {
      const nextBtn = e.target.closest("[data-wizard-next]");
      if (nextBtn) {
        e.preventDefault();
        goTo(current + 1);
      }
      const prevBtn = e.target.closest("[data-wizard-prev]");
      if (prevBtn) {
        e.preventDefault();
        goTo(current - 1);
      }
      const jumpBtn = e.target.closest("[data-wizard-jump]");
      if (jumpBtn) {
        e.preventDefault();
        goTo(parseInt(jumpBtn.getAttribute("data-wizard-jump"), 10));
      }
    });

    goTo(0);
    return { goTo };
  }

  /* =========================================================================
     1. Funeral & Service Wishes Wizard
     ========================================================================= */
  function initFuneralWizard() {
    const root = document.getElementById("funeral-wizard-root");
    if (!root) return;

    const initialScript = document.getElementById("funeral-initial-data");
    const state = initialScript ? JSON.parse(initialScript.textContent || "{}") : {};
    if (!Array.isArray(state.songs)) state.songs = [];

    const form = document.getElementById("funeral-wizard-form");
    const payloadInput = document.getElementById("id-funeral-payload");

    function syncChoiceCards() {
      root.querySelectorAll(".choice-card").forEach((card) => {
        const radio = card.querySelector('input[type="radio"]');
        if (!radio) return;
        card.classList.toggle("is-selected", radio.checked);
      });
    }

    function updateConditionals() {
      const disp = state.disposition || "undecided";
      const burialPanel = document.getElementById("subpanel-burial");
      const cremationPanel = document.getElementById("subpanel-cremation");
      const donationPanel = document.getElementById("subpanel-donation");
      if (burialPanel) burialPanel.hidden = !(disp === "burial" || disp === "green_burial");
      if (cremationPanel) cremationPanel.hidden = disp !== "cremation";
      if (donationPanel) donationPanel.hidden = disp !== "body_donation";

      const charityWrap = document.getElementById("charity-name-wrap");
      if (charityWrap) {
        charityWrap.hidden = state.flowers_preference !== "charity_in_lieu";
      }
    }

    function renderSongs() {
      const list = document.getElementById("songs-list");
      if (!list) return;
      if (!state.songs.length) {
        list.innerHTML = '<p class="muted" style="margin:0;">No songs added yet—add a favorite hymn, classical piece, or album below.</p>';
        return;
      }
      list.innerHTML = state.songs
        .map(
          (song, i) => `
          <span class="tag-list-item">
            <span>${escapeHtml(song)}</span>
            <button type="button" class="tag-list-remove" data-remove-song="${i}" aria-label="Remove ${escapeHtml(song)}">&times;</button>
          </span>`
        )
        .join(" ");
    }

    function labelForRadio(name, val) {
      if (!val) return "";
      const input = root.querySelector(`input[name="${name}"][value="${CSS.escape(val)}"]`);
      if (!input) return val;
      const card = input.closest(".choice-card");
      const titleEl = card ? card.querySelector(".choice-card-title span:first-child") : null;
      return titleEl ? titleEl.textContent.trim() : val;
    }

    function labelForSelect(id, val) {
      const sel = document.getElementById(id);
      if (!sel || !val) return "";
      const opt = Array.from(sel.options).find((o) => o.value === val);
      return opt ? opt.textContent.trim() : val;
    }

    function renderReview() {
      const reviewEl = document.getElementById("funeral-review-body");
      if (!reviewEl) return;

      const rows = [
        ["Care & disposition", labelForRadio("disposition", state.disposition) || "Undecided"],
      ];
      if (state.disposition === "burial" || state.disposition === "green_burial") {
        if (state.casket_viewing) rows.push(["Casket & viewing", labelForRadio("casket_viewing", state.casket_viewing)]);
        if (state.cemetery_status) rows.push(["Cemetery / plot status", state.cemetery_status]);
      }
      if (state.disposition === "cremation" && state.ashes_preference) {
        rows.push(["Ashes / urn wishes", labelForRadio("ashes_preference", state.ashes_preference)]);
      }
      if (state.resting_location_notes) rows.push(["Resting place notes", state.resting_location_notes]);
      if (state.gathering_style) rows.push(["Gathering style", labelForRadio("gathering_style", state.gathering_style)]);
      if (state.guest_size) rows.push(["Expected guest count", labelForSelect("fw-guest-size", state.guest_size)]);
      if (state.tone) rows.push(["Tone & feel", labelForSelect("fw-tone", state.tone)]);
      if (state.livestream) rows.push(["Livestream", labelForSelect("fw-livestream", state.livestream)]);
      if (state.venue_type) {
        let v = labelForRadio("venue_type", state.venue_type);
        if (state.venue_name) v += ` — ${state.venue_name}`;
        if (state.venue_city) v += ` (${state.venue_city})`;
        rows.push(["Venue", v]);
      }
      if (state.reception) rows.push(["Reception / food", labelForSelect("fw-reception", state.reception)]);
      if (state.songs.length) rows.push(["Favorite music", state.songs.join("; ")]);
      if (state.readings) rows.push(["Readings & poems", state.readings]);
      if (state.speakers) rows.push(["Speakers / officiant", state.speakers]);
      if (state.flowers_preference) {
        let fl = labelForSelect("fw-flowers", state.flowers_preference);
        if (state.charity_name && state.flowers_preference === "charity_in_lieu") {
          fl += ` — ${state.charity_name}`;
        }
        rows.push(["Flowers / donations", fl]);
      }
      if (state.dress_or_special_note) rows.push(["Dress code / special note", state.dress_or_special_note]);
      if (state.extra_service_notes) rows.push(["Additional notes", state.extra_service_notes]);

      reviewEl.innerHTML =
        '<dl style="margin:0;">' +
        rows
          .map(
            ([k, v]) =>
              `<dt style="font-weight:700;margin-top:0.65rem;">${escapeHtml(k)}</dt><dd style="margin:0.15rem 0 0;color:var(--ink-secondary);">${escapeHtml(v)}</dd>`
          )
          .join("") +
        "</dl>";
    }

    // Bind radios
    root.querySelectorAll('input[type="radio"]').forEach((radio) => {
      const key = radio.name;
      if (state[key] && radio.value === state[key]) {
        radio.checked = true;
      }
      radio.addEventListener("change", () => {
        state[key] = radio.value;
        syncChoiceCards();
        updateConditionals();
      });
    });

    // Bind text/select fields via data-fw-field
    root.querySelectorAll("[data-fw-field]").forEach((el) => {
      const key = el.getAttribute("data-fw-field");
      if (state[key] !== undefined && state[key] !== null) {
        el.value = state[key];
      }
      const handler = () => {
        state[key] = el.value;
        updateConditionals();
      };
      el.addEventListener("input", handler);
      el.addEventListener("change", handler);
    });

    // Songs add/remove
    const addSongBtn = document.getElementById("btn-add-song");
    const songInput = document.getElementById("fw-song-input");
    if (addSongBtn && songInput) {
      const addSong = () => {
        const val = songInput.value.trim();
        if (!val) return;
        state.songs.push(val);
        songInput.value = "";
        renderSongs();
      };
      addSongBtn.addEventListener("click", addSong);
      songInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter") {
          e.preventDefault();
          addSong();
        }
      });
    }

    root.addEventListener("click", (e) => {
      const rem = e.target.closest("[data-remove-song]");
      if (rem) {
        const idx = parseInt(rem.getAttribute("data-remove-song"), 10);
        state.songs.splice(idx, 1);
        renderSongs();
      }
    });

    syncChoiceCards();
    updateConditionals();
    renderSongs();

    setupStepper(root, (stepIdx) => {
      if (stepIdx === 4) renderReview();
    });

    if (form && payloadInput) {
      form.addEventListener("submit", () => {
        payloadInput.value = JSON.stringify(state);
      });
    }
  }

  /* =========================================================================
     2. Estate & Asset Distribution Planner Wizard
     ========================================================================= */
  function initEstateWizard() {
    const root = document.getElementById("estate-wizard-root");
    if (!root) return;

    const initialScript = document.getElementById("estate-initial-data");
    const catsScript = document.getElementById("estate-categories-data");
    const state = initialScript ? JSON.parse(initialScript.textContent || "{}") : {};
    const categories = catsScript ? JSON.parse(catsScript.textContent || "[]") : [];

    if (!Array.isArray(state.assets)) state.assets = [];
    if (!Array.isArray(state.recipients)) state.recipients = [];
    if (!Array.isArray(state.specific_gifts)) state.specific_gifts = [];
    if (!Array.isArray(state.checked_questions)) state.checked_questions = [];

    const form = document.getElementById("estate-wizard-form");
    const payloadInput = document.getElementById("id-estate-payload");

    function calcTotals() {
      const totalAssets = state.assets.reduce((acc, a) => acc + (Number(a.estimated_value) || 0), 0);
      const totalDebt = state.assets.reduce((acc, a) => acc + (Number(a.estimated_debt) || 0), 0);
      const netEstate = Math.max(0, totalAssets - totalDebt);
      const specificCash = state.specific_gifts.reduce((acc, g) => acc + (Number(g.cash_value) || 0), 0);
      const residuaryPool = Math.max(0, netEstate - specificCash);
      const totalPct = Math.round(
        state.recipients.reduce((acc, r) => acc + (Number(r.share_percent) || 0), 0) * 10
      ) / 10;
      const groups = { family: 0, friend: 0, cause: 0 };
      state.recipients.forEach((r) => {
        const t = groups[r.type] !== undefined ? r.type : "family";
        groups[t] = Math.round((groups[t] + (Number(r.share_percent) || 0)) * 10) / 10;
      });
      return { totalAssets, totalDebt, netEstate, specificCash, residuaryPool, totalPct, groups };
    }

    function updateTallyDisplays() {
      const t = calcTotals();
      const setTxt = (id, val) => {
        const el = document.getElementById(id);
        if (el) el.textContent = val;
      };
      setTxt("tally-total-assets", formatMoney(t.totalAssets));
      setTxt("tally-total-debt", formatMoney(t.totalDebt));
      setTxt("tally-net-estate", formatMoney(t.netEstate));
      setTxt("dist-net-estate", formatMoney(t.netEstate));
      setTxt("dist-specific-cash", formatMoney(t.specificCash));
      setTxt("dist-residuary-pool", formatMoney(t.residuaryPool));

      // Allocation bar & status
      const bar = document.getElementById("allocation-bar");
      const status = document.getElementById("allocation-status");
      const legend = document.getElementById("allocation-legend");
      if (bar) {
        const scale = t.totalPct > 100 ? 100 / t.totalPct : 1;
        const famW = Math.max(0, t.groups.family * scale);
        const friW = Math.max(0, t.groups.friend * scale);
        const cauW = Math.max(0, t.groups.cause * scale);
        bar.innerHTML = `
          <div class="alloc-seg alloc-seg--family" style="width:${famW}%"></div>
          <div class="alloc-seg alloc-seg--friend" style="width:${friW}%"></div>
          <div class="alloc-seg alloc-seg--cause" style="width:${cauW}%"></div>
        `;
      }
      if (status) {
        const rem = Math.round((100 - t.totalPct) * 10) / 10;
        if (state.recipients.length === 0) {
          status.className = "alert alert-info";
          status.textContent = "Add at least one family member, friend, or charity below to design your distribution split.";
        } else if (Math.abs(rem) < 0.05) {
          status.className = "alert alert-success";
          status.textContent = "Balanced at 100% allocated across your chosen recipients.";
        } else if (rem > 0) {
          status.className = "alert alert-warning";
          status.textContent = `${t.totalPct}% allocated — ${rem}% remaining unallocated (${formatMoney(t.residuaryPool * rem / 100)} est.).`;
        } else {
          status.className = "alert alert-danger";
          status.textContent = `Over-allocated at ${t.totalPct}% (exceeds 100% by ${Math.abs(rem)}%). Please adjust sliders so the total equals 100%.`;
        }
      }
      if (legend) {
        legend.innerHTML = `
          <span><span class="legend-dot alloc-seg--family"></span>Family: <strong>${t.groups.family}%</strong> (${formatMoney(t.residuaryPool * t.groups.family / 100)})</span>
          <span><span class="legend-dot alloc-seg--friend"></span>Friends: <strong>${t.groups.friend}%</strong> (${formatMoney(t.residuaryPool * t.groups.friend / 100)})</span>
          <span><span class="legend-dot alloc-seg--cause"></span>Causes: <strong>${t.groups.cause}%</strong> (${formatMoney(t.residuaryPool * t.groups.cause / 100)})</span>
        `;
      }

      // Live dollar amounts on slider rows without losing input focus
      state.recipients.forEach((r, idx) => {
        const amtEl = document.getElementById(`rec-est-amt-${idx}`);
        if (amtEl) {
          amtEl.textContent = formatMoney(t.residuaryPool * ((Number(r.share_percent) || 0) / 100));
        }
      });
    }

    function renderRecipientsStep1() {
      const container = document.getElementById("recipients-step1-list");
      if (!container) return;
      if (!state.recipients.length) {
        container.innerHTML = '<p class="muted">No recipients added yet. Add family members, close friends, or charities/causes you care about.</p>';
        return;
      }
      container.innerHTML = state.recipients
        .map(
          (r, i) => `
        <div class="repeater-row">
          <div class="repeater-grid-recipient">
            <div>
              <label for="rec-name-${i}">Name (person or cause)</label>
              <input id="rec-name-${i}" type="text" value="${escapeHtml(r.name)}" data-rec-idx="${i}" data-rec-key="name" placeholder="e.g., Clara Pendelton or Local Library">
            </div>
            <div>
              <label for="rec-type-${i}">Group</label>
              <select id="rec-type-${i}" data-rec-idx="${i}" data-rec-key="type">
                <option value="family" ${r.type === "family" ? "selected" : ""}>Family</option>
                <option value="friend" ${r.type === "friend" ? "selected" : ""}>Friend</option>
                <option value="cause" ${r.type === "cause" ? "selected" : ""}>Charity / Cause</option>
              </select>
            </div>
            <div>
              <label for="rec-rel-${i}">Relationship or note</label>
              <input id="rec-rel-${i}" type="text" value="${escapeHtml(r.relationship)}" data-rec-idx="${i}" data-rec-key="relationship" placeholder="e.g., Daughter, Best friend, Youth fund">
            </div>
            <div>
              <button type="button" class="btn btn-secondary btn-sm" data-remove-rec="${i}">Remove</button>
            </div>
          </div>
        </div>`
        )
        .join("");
    }

    function renderAssets() {
      const container = document.getElementById("assets-list");
      if (!container) return;
      if (!state.assets.length) {
        container.innerHTML = '<p class="muted">Use the quick-add chips above or click “Add asset row” to begin tallying high-level asset categories.</p>';
        updateTallyDisplays();
        return;
      }
      const catOptions = (selected) =>
        categories
          .map(([k, lbl]) => `<option value="${k}" ${k === selected ? "selected" : ""}>${escapeHtml(lbl)}</option>`)
          .join("");

      container.innerHTML = state.assets
        .map(
          (a, i) => `
        <div class="repeater-row">
          <div class="repeater-grid-asset">
            <div>
              <label for="asset-cat-${i}">Category</label>
              <select id="asset-cat-${i}" data-asset-idx="${i}" data-asset-key="category">${catOptions(a.category)}</select>
            </div>
            <div>
              <label for="asset-label-${i}">Friendly description (no account #s)</label>
              <input id="asset-label-${i}" type="text" value="${escapeHtml(a.label)}" data-asset-idx="${i}" data-asset-key="label" placeholder="e.g., Rowhouse in Capitol Hill">
            </div>
            <div>
              <label for="asset-val-${i}">Est. value ($)</label>
              <input id="asset-val-${i}" type="number" min="0" step="100" value="${Number(a.estimated_value) || 0}" data-asset-idx="${i}" data-asset-key="estimated_value">
            </div>
            <div>
              <label for="asset-debt-${i}">Est. loan/debt ($)</label>
              <input id="asset-debt-${i}" type="number" min="0" step="100" value="${Number(a.estimated_debt) || 0}" data-asset-idx="${i}" data-asset-key="estimated_debt">
            </div>
            <div>
              <button type="button" class="btn btn-secondary btn-sm" data-remove-asset="${i}">Remove</button>
            </div>
          </div>
          <div style="margin-top:0.55rem;">
            <label for="asset-own-${i}" style="font-size:0.86rem;">Ownership / beneficiary note (optional)</label>
            <input id="asset-own-${i}" type="text" value="${escapeHtml(a.ownership_note)}" data-asset-idx="${i}" data-asset-key="ownership_note" placeholder="e.g., Joint with spouse, beneficiary form on file, or part of estate">
          </div>
        </div>`
        )
        .join("");
      updateTallyDisplays();
    }

    function renderDistribution() {
      const giftsContainer = document.getElementById("specific-gifts-list");
      if (giftsContainer) {
        if (!state.specific_gifts.length) {
          giftsContainer.innerHTML = '<p class="muted">Optional: assign specific keepsakes (like family heirlooms or tools) or fixed dollar gifts before splitting the remainder.</p>';
        } else {
          giftsContainer.innerHTML = state.specific_gifts
            .map(
              (g, i) => `
            <div class="repeater-row">
              <div class="repeater-grid-recipient">
                <div>
                  <label for="gift-item-${i}">Specific keepsake or gift</label>
                  <input id="gift-item-${i}" type="text" value="${escapeHtml(g.item)}" data-gift-idx="${i}" data-gift-key="item" placeholder="e.g., Cherry bookshelf or Memorial scholarship gift">
                </div>
                <div>
                  <label for="gift-rec-${i}">Intended recipient</label>
                  <input id="gift-rec-${i}" type="text" value="${escapeHtml(g.recipient_name)}" data-gift-idx="${i}" data-gift-key="recipient_name" list="recipient-names-datalist" placeholder="Name or cause">
                </div>
                <div>
                  <label for="gift-cash-${i}">Fixed cash amount ($ if any)</label>
                  <input id="gift-cash-${i}" type="number" min="0" step="100" value="${Number(g.cash_value) || 0}" data-gift-idx="${i}" data-gift-key="cash_value">
                </div>
                <div>
                  <button type="button" class="btn btn-secondary btn-sm" data-remove-gift="${i}">Remove</button>
                </div>
              </div>
            </div>`
            )
            .join("");
        }
      }

      const datalist = document.getElementById("recipient-names-datalist");
      if (datalist) {
        datalist.innerHTML = state.recipients.map((r) => `<option value="${escapeHtml(r.name)}"></option>`).join("");
      }

      const slidersContainer = document.getElementById("distribution-sliders-list");
      if (slidersContainer) {
        const t = calcTotals();
        if (!state.recipients.length) {
          slidersContainer.innerHTML = '<p class="muted">No recipients yet—add a family member, friend, or charity below or on Step 1.</p>';
        } else {
          const badgeClass = (type) => (type === "family" ? "tag-private" : type === "friend" ? "tag-memorial" : "tag-warn");
          const typeName = (type) => (type === "family" ? "Family" : type === "friend" ? "Friend" : "Cause");
          slidersContainer.innerHTML = state.recipients
            .map((r, i) => {
              const pct = Number(r.share_percent) || 0;
              const estAmt = t.residuaryPool * (pct / 100);
              return `
              <div class="share-slider-row">
                <div>
                  <strong>${escapeHtml(r.name || "Unnamed recipient")}</strong>
                  <div><span class="tag ${badgeClass(r.type)}">${typeName(r.type)}</span>${r.relationship ? ` <span class="muted">${escapeHtml(r.relationship)}</span>` : ""}</div>
                </div>
                <div>
                  <label for="share-range-${i}" class="muted" style="font-size:0.82rem;margin-bottom:0.15rem;">Remainder share</label>
                  <input id="share-range-${i}" class="share-slider" type="range" min="0" max="100" step="1" value="${pct}" data-share-idx="${i}">
                </div>
                <div>
                  <label for="share-num-${i}" class="muted" style="font-size:0.82rem;margin-bottom:0.15rem;">Percent</label>
                  <input id="share-num-${i}" type="number" min="0" max="100" step="0.5" value="${pct}" data-share-idx="${i}">
                </div>
                <div style="text-align:right;">
                  <div class="muted" style="font-size:0.8rem;">Est. share</div>
                  <strong id="rec-est-amt-${i}" style="font-family:var(--font-serif);font-size:1.15rem;">${formatMoney(estAmt)}</strong>
                </div>
              </div>`;
            })
            .join("");
        }
      }
      updateTallyDisplays();
    }

    function renderEstateReview() {
      const review = document.getElementById("estate-review-body");
      if (!review) return;
      const t = calcTotals();
      const assetsHtml = state.assets.length
        ? "<ul>" +
          state.assets
            .map(
              (a) =>
                `<li><strong>${escapeHtml(a.label)}</strong>: ${formatMoney(a.estimated_value)}` +
                (Number(a.estimated_debt) > 0 ? ` (less ${formatMoney(a.estimated_debt)} debt)` : "") +
                (a.ownership_note ? ` — <span class="muted">${escapeHtml(a.ownership_note)}</span>` : "") +
                "</li>"
            )
            .join("") +
          "</ul>"
        : '<p class="muted">No assets tallied yet.</p>';

      const giftsHtml = state.specific_gifts.length
        ? "<ul>" +
          state.specific_gifts
            .map(
              (g) =>
                `<li><strong>${escapeHtml(g.item)}</strong> → ${escapeHtml(g.recipient_name)}` +
                (Number(g.cash_value) > 0 ? ` (${formatMoney(g.cash_value)})` : "") +
                "</li>"
            )
            .join("") +
          "</ul>"
        : '<p class="muted">No specific keepsakes or fixed cash gifts listed.</p>';

      const splitHtml = state.recipients.length
        ? "<ul>" +
          state.recipients
            .map((r) => {
              const pct = Number(r.share_percent) || 0;
              return `<li><strong>${escapeHtml(r.name)}</strong> (${escapeHtml(r.type)}): <strong>${pct}%</strong> (~${formatMoney(t.residuaryPool * pct / 100)} est.)</li>`;
            })
            .join("") +
          "</ul>"
        : '<p class="muted">No remainder recipients configured.</p>';

      review.innerHTML = `
        <div class="tally-grid">
          <div class="tally-stat"><div class="tally-label">Est. Total Assets</div><div class="tally-value">${formatMoney(t.totalAssets)}</div></div>
          <div class="tally-stat"><div class="tally-label">Est. Net Estate</div><div class="tally-value">${formatMoney(t.netEstate)}</div></div>
          <div class="tally-stat tally-stat--highlight"><div class="tally-label">Allocated Remainder</div><div class="tally-value">${t.totalPct}%</div></div>
        </div>
        <h3>Tallied Asset Categories (${state.assets.length})</h3>
        ${assetsHtml}
        <h3>Specific Keepsakes &amp; Fixed Gifts (${state.specific_gifts.length})</h3>
        ${giftsHtml}
        <h3>Remainder Distribution Split (${t.totalPct}% of ${formatMoney(t.residuaryPool)} est. pool)</h3>
        ${splitHtml}
      `;
    }

    // Quick-add asset chips
    root.querySelectorAll("[data-quick-asset-cat]").forEach((chip) => {
      chip.addEventListener("click", () => {
        state.assets.push({
          id: "a-" + Date.now(),
          category: chip.getAttribute("data-quick-asset-cat"),
          label: chip.getAttribute("data-quick-asset-label"),
          estimated_value: 0,
          estimated_debt: 0,
          ownership_note: "",
        });
        renderAssets();
      });
    });

    const addAssetBtn = document.getElementById("btn-add-asset");
    if (addAssetBtn) {
      addAssetBtn.addEventListener("click", () => {
        state.assets.push({ id: "a-" + Date.now(), category: "bank_cash", label: "", estimated_value: 0, estimated_debt: 0, ownership_note: "" });
        renderAssets();
      });
    }

    function addRecipient(type) {
      state.recipients.push({ id: "r-" + Date.now(), name: "", type: type || "family", relationship: "", share_percent: 0 });
      renderRecipientsStep1();
      renderDistribution();
    }

    root.querySelectorAll("[data-add-recipient-type]").forEach((btn) => {
      btn.addEventListener("click", () => addRecipient(btn.getAttribute("data-add-recipient-type")));
    });

    const addGiftBtn = document.getElementById("btn-add-gift");
    if (addGiftBtn) {
      addGiftBtn.addEventListener("click", () => {
        state.specific_gifts.push({ id: "g-" + Date.now(), item: "", recipient_name: "", recipient_type: "family", cash_value: 0, note: "" });
        renderDistribution();
      });
    }

    const splitEquallyBtn = document.getElementById("btn-split-equally");
    if (splitEquallyBtn) {
      splitEquallyBtn.addEventListener("click", () => {
        const count = state.recipients.length;
        if (!count) return;
        const base = Math.floor((1000 / count)) / 10;
        let running = 0;
        state.recipients.forEach((r, idx) => {
          if (idx === count - 1) {
            r.share_percent = Math.round((100 - running) * 10) / 10;
          } else {
            r.share_percent = base;
            running = Math.round((running + base) * 10) / 10;
          }
        });
        renderDistribution();
      });
    }

    // Delegated input & remove listeners
    root.addEventListener("input", (e) => {
      const target = e.target;
      if (target.hasAttribute("data-asset-idx")) {
        const idx = parseInt(target.getAttribute("data-asset-idx"), 10);
        const key = target.getAttribute("data-asset-key");
        state.assets[idx][key] = key === "estimated_value" || key === "estimated_debt" ? Number(target.value) || 0 : target.value;
        updateTallyDisplays();
      } else if (target.hasAttribute("data-rec-idx")) {
        const idx = parseInt(target.getAttribute("data-rec-idx"), 10);
        const key = target.getAttribute("data-rec-key");
        state.recipients[idx][key] = target.value;
      } else if (target.hasAttribute("data-gift-idx")) {
        const idx = parseInt(target.getAttribute("data-gift-idx"), 10);
        const key = target.getAttribute("data-gift-key");
        state.specific_gifts[idx][key] = key === "cash_value" ? Number(target.value) || 0 : target.value;
        updateTallyDisplays();
      } else if (target.hasAttribute("data-share-idx")) {
        const idx = parseInt(target.getAttribute("data-share-idx"), 10);
        const val = Math.max(0, Math.min(100, Number(target.value) || 0));
        state.recipients[idx].share_percent = val;
        const rangeEl = document.getElementById(`share-range-${idx}`);
        const numEl = document.getElementById(`share-num-${idx}`);
        if (rangeEl && target !== rangeEl) rangeEl.value = val;
        if (numEl && target !== numEl) numEl.value = val;
        updateTallyDisplays();
      }
    });

    root.addEventListener("change", (e) => {
      const target = e.target;
      if (target.hasAttribute("data-asset-idx") || target.hasAttribute("data-rec-idx")) {
        updateTallyDisplays();
      }
      if (target.classList.contains("counsel-q-checkbox")) {
        state.checked_questions = Array.from(root.querySelectorAll(".counsel-q-checkbox:checked")).map((c) => c.value);
      }
    });

    root.addEventListener("click", (e) => {
      const remA = e.target.closest("[data-remove-asset]");
      if (remA) {
        state.assets.splice(parseInt(remA.getAttribute("data-remove-asset"), 10), 1);
        renderAssets();
        return;
      }
      const remR = e.target.closest("[data-remove-rec]");
      if (remR) {
        state.recipients.splice(parseInt(remR.getAttribute("data-remove-rec"), 10), 1);
        renderRecipientsStep1();
        renderDistribution();
        return;
      }
      const remG = e.target.closest("[data-remove-gift]");
      if (remG) {
        state.specific_gifts.splice(parseInt(remG.getAttribute("data-remove-gift"), 10), 1);
        renderDistribution();
      }
    });

    // Hydrate checked counsel questions
    root.querySelectorAll(".counsel-q-checkbox").forEach((cb) => {
      cb.checked = state.checked_questions.includes(cb.value);
    });

    renderRecipientsStep1();
    renderAssets();
    renderDistribution();

    setupStepper(root, (stepIdx) => {
      if (stepIdx === 2) renderDistribution();
      if (stepIdx === 4) renderEstateReview();
    });

    if (form && payloadInput) {
      form.addEventListener("submit", () => {
        payloadInput.value = JSON.stringify(state);
      });
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    initFuneralWizard();
    initEstateWizard();
  });
})();
