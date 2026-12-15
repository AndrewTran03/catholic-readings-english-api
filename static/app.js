/**
 * @typedef {Object} AdditionalReadings
 * @property {string} [secondPsalm]
 * @property {string} [secondPsalmRefrain]
 * @property {string} [secondPsalmText]
 * @property {string} [thirdReading]
 * @property {string} [thirdPsalm]
 * @property {string} [thirdPsalmRefrain]
 * @property {string} [thirdPsalmText]
 * @property {string} [fourthReading]
 * @property {string} [fourthPsalm]
 * @property {string} [fourthPsalmRefrain]
 * @property {string} [fourthPsalmText]
 * @property {string} [fifthReading]
 * @property {string} [fifthPsalm]
 * @property {string} [fifthPsalmRefrain]
 * @property {string} [fifthPsalmText]
 * @property {string} [sixthReading]
 * @property {string} [sixthPsalm]
 * @property {string} [sixthPsalmRefrain]
 * @property {string} [sixthPsalmText]
 * @property {string} [seventhReading]
 * @property {string} [seventhPsalm]
 * @property {string} [seventhPsalmRefrain]
 * @property {string} [seventhPsalmText]
 * @property {string} [epistle]
 */

/**
 * @typedef {Object} ReadingsContent
 * @property {string} [firstReading]
 * @property {string} [psalm]
 * @property {string} [psalmRefrain]
 * @property {string} [psalmText]
 * @property {string} [secondReading]
 * @property {AdditionalReadings} [additionalReadings]
 * @property {string} [gospelAcclamation]
 * @property {string} [gospelAcclamationText]
 * @property {string} [gospel]
 */

/**
 * @typedef {Object} DailyReadingPayload
 * @property {string} date
 * @property {string} season
 * @property {string} [title]
 * @property {string} [lectionary]
 * @property {string} sourceLink
 * @property {ReadingsContent} [readings]
 */

/** @type {HTMLInputElement} */
const dateInput = document.getElementById("reading-date");

/** @type {HTMLButtonElement} */
const fetchBtn = document.getElementById("fetch-btn");

/** @type {HTMLElement} */
const statusEl = document.getElementById("status");

/** @type {HTMLElement} */
const cardEl = document.getElementById("rendered-card");

/** @type {HTMLElement} */
const rawJsonEl = document.getElementById("raw-json");

/** @type {HTMLElement | null} */
const dateRangeEl = document.getElementById("date-range");

/**
 * Escapes special HTML characters (`&`, `<`, `>`) to prevent XSS when injecting text into `innerHTML`.
 *
 * @param {unknown} text - The value to convert to a string and escape.
 * @returns {string} The HTML-escaped string.
 */
function escapeHtml(text) {
  return String(text)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
}

/**
 * Fetches the liturgical readings JSON for the selected date and renders both
 * the formatted reading card and the raw JSON output.
 *
 * @async
 * @returns {Promise<void>}
 */
async function loadReadings() {
  /** @type {string} */
  const val = dateInput.value;
  if (!val) {
    return;
  }

  const [year, month, day] = val.split("-");
  /** @type {string} */
  const relUrl = `./readings/${year}/${month}-${day}.json`;
  statusEl.textContent = `Fetching ${relUrl}...`;
  cardEl.hidden = true;

  try {
    /** @type {Response} */
    const res = await fetch(relUrl);
    if (!res.ok) {
      throw new Error(
        `HTTP ${res.status} — reading not yet published for ${val}`,
      );
    }

    /** @type {DailyReadingPayload} */
    const data = await res.json();
    statusEl.textContent = "";
    rawJsonEl.textContent = JSON.stringify(data, null, 2);

    /** @type {ReadingsContent} */
    const r = data.readings || {};
    /** @type {Record<string, string | undefined>} */
    const flat = { ...r, ...(r.additionalReadings || {}) };

    /**
     * Tuple list mapping English UI labels to reading property keys:
     * `[readingLabel, psalmLabel, readingKey, psalmKey, psalmTextKey]`
     *
     * @type {Array<[string, string, string, string, string]>}
     */
    const readingSlots = [
      ["Reading I", "Responsorial Psalm", "firstReading", "psalm", "psalmText"],
      [
        "Reading II",
        "Responsorial Psalm II",
        "secondReading",
        "secondPsalm",
        "secondPsalmText",
      ],
      [
        "Reading III",
        "Responsorial Psalm III",
        "thirdReading",
        "thirdPsalm",
        "thirdPsalmText",
      ],
      [
        "Reading IV",
        "Responsorial Psalm IV",
        "fourthReading",
        "fourthPsalm",
        "fourthPsalmText",
      ],
      [
        "Reading V",
        "Responsorial Psalm V",
        "fifthReading",
        "fifthPsalm",
        "fifthPsalmText",
      ],
      [
        "Reading VI",
        "Responsorial Psalm VI",
        "sixthReading",
        "sixthPsalm",
        "sixthPsalmText",
      ],
      [
        "Reading VII",
        "Responsorial Psalm VII",
        "seventhReading",
        "seventhPsalm",
        "seventhPsalmText",
      ],
    ];

    /** @type {string} */
    const readingsHtml = readingSlots
      .map(([rLabel, pLabel, rKey, pKey, ptKey]) => {
        let chunk = "";
        if (flat[rKey])
          chunk += `<p><strong>${rLabel}:</strong> ${escapeHtml(flat[rKey])}</p>`;
        if (flat[pKey])
          chunk += `<p><strong>${pLabel}:</strong> ${escapeHtml(flat[pKey])}</p>`;
        if (flat[ptKey])
          chunk += `<div class="psalm-block">${escapeHtml(flat[ptKey])}</div>`;
        return chunk;
      })
      .join("");

    const subtitleParts = [];
    if (data.title) subtitleParts.push(escapeHtml(data.title));
    if (data.lectionary)
      subtitleParts.push(`Lectionary: ${escapeHtml(data.lectionary)}`);

    cardEl.innerHTML = `
        <h3>${escapeHtml(data.date)} &mdash; ${escapeHtml(data.season)}</h3>
        ${subtitleParts.length ? `<p><em>${subtitleParts.join(" &middot; ")}</em></p>` : ""}
        ${readingsHtml}
        ${flat.epistle ? `<p><strong>Epistle:</strong> ${escapeHtml(flat.epistle)}</p>` : ""}
        ${r.gospelAcclamation || r.gospelAcclamationText ? `<p><strong>Gospel Acclamation${r.gospelAcclamation ? ` (${escapeHtml(r.gospelAcclamation)})` : ""}:</strong></p><div class="psalm-block">${escapeHtml(r.gospelAcclamationText || "")}</div>` : ""}
        <p><strong>Gospel:</strong> ${escapeHtml(r.gospel || "—")}</p>
        <p><a href="${escapeHtml(data.sourceLink)}" target="_blank" rel="noopener">Verify on USCCB</a></p>
    `;
    cardEl.hidden = false;
  } catch (err) {
    statusEl.textContent = err instanceof Error ? err.message : String(err);
    rawJsonEl.textContent = "{}";
  }
}

/**
 * Returns today's local date formatted as `YYYY-MM-DD` for `<input type="date">`.
 *
 * @returns {string}
 */
function getTodayLocalDate() {
  const now = new Date();
  const year = now.getFullYear();
  const month = String(now.getMonth() + 1).padStart(2, "0");
  const day = String(now.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

/**
 * Formats an ISO date (`YYYY-MM-DD`) as `MM-DD-YYYY`.
 *
 * @param {string} isoDate
 * @returns {string}
 */
function formatDisplayDate(isoDate) {
  const [year, month, day] = isoDate.split("-");
  return `${month}-${day}-${year}`;
}

/**
 * Loads `./readings/index.json` (generated from the `readings/` directory) to
 * dynamically populate the supported date range and constrain `<input type="date">`.
 *
 * @async
 * @returns {Promise<void>}
 */
async function loadDateRange() {
  try {
    const res = await fetch("./readings/index.json");
    if (!res.ok) {
      throw new Error(`HTTP ${res.status}`);
    }
    const manifest = await res.json();
    const yearEntries = Object.values(manifest.years || {});
    const firstDates = yearEntries.map((y) => y.firstDate).filter(Boolean).sort();
    const lastDates = yearEntries.map((y) => y.lastDate).filter(Boolean).sort();

    if (firstDates.length && lastDates.length) {
      const minDate = firstDates[0];
      const maxDate = lastDates[lastDates.length - 1];
      dateInput.min = minDate;
      dateInput.max = maxDate;
      if (dateRangeEl) {
        dateRangeEl.textContent = `${formatDisplayDate(minDate)} to ${formatDisplayDate(maxDate)}`;
      }
      // Clamp initial selection into the available range if today is outside it.
      if (dateInput.value < minDate) dateInput.value = minDate;
      if (dateInput.value > maxDate) dateInput.value = maxDate;
    } else if (dateRangeEl) {
      dateRangeEl.textContent = "No readings published yet";
    }
  } catch {
    if (dateRangeEl) {
      dateRangeEl.textContent = "01-01-2025 onward";
    }
  }
}

dateInput.value = getTodayLocalDate();
fetchBtn.addEventListener("click", loadReadings);
loadDateRange().then(loadReadings);
