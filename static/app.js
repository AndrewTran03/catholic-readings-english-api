/**
 * @typedef {Object} AdditionalReadings
 * @property {string} [secondPsalm]
 * @property {string} [secondPsalmRefrain]
 * @property {string} [secondPsalmText]
 * @property {string} [thirdReading]
 * @property {string} [thirdReadingText]
 * @property {string} [thirdPsalm]
 * @property {string} [thirdPsalmRefrain]
 * @property {string} [thirdPsalmText]
 * @property {string} [fourthReading]
 * @property {string} [fourthReadingText]
 * @property {string} [fourthPsalm]
 * @property {string} [fourthPsalmRefrain]
 * @property {string} [fourthPsalmText]
 * @property {string} [fifthReading]
 * @property {string} [fifthReadingText]
 * @property {string} [fifthPsalm]
 * @property {string} [fifthPsalmRefrain]
 * @property {string} [fifthPsalmText]
 * @property {string} [sixthReading]
 * @property {string} [sixthReadingText]
 * @property {string} [sixthPsalm]
 * @property {string} [sixthPsalmRefrain]
 * @property {string} [sixthPsalmText]
 * @property {string} [seventhReading]
 * @property {string} [seventhReadingText]
 * @property {string} [seventhPsalm]
 * @property {string} [seventhPsalmRefrain]
 * @property {string} [seventhPsalmText]
 * @property {string} [epistle]
 * @property {string} [epistleText]
 */

/**
 * @typedef {Object} ReadingsContent
 * @property {string} [firstReading]
 * @property {string} [firstReadingText]
 * @property {string} [psalm]
 * @property {string} [psalmRefrain]
 * @property {string} [psalmText]
 * @property {string} [secondReading]
 * @property {string} [secondReadingText]
 * @property {AdditionalReadings} [additionalReadings]
 * @property {string} [gospelAcclamation]
 * @property {string} [gospelAcclamationText]
 * @property {string} [gospel]
 * @property {string} [gospelText]
 */

/**
 * @typedef {Object} AdditionalMass
 * @property {string} name
 * @property {ReadingsContent} readings
 */

/**
 * @typedef {Object} DailyReadingPayload
 * @property {string} date
 * @property {string} season
 * @property {string} [title]
 * @property {string} [lectionary]
 * @property {string} sourceLink
 * @property {ReadingsContent} [readings]
 * @property {AdditionalMass[]} [additionalMasses]
 */

/**
 * @typedef {Object} YearManifestEntry
 * @property {number} count
 * @property {number} expectedDays
 * @property {number} missingCount
 * @property {boolean} complete
 * @property {string} [firstDate]
 * @property {string} [lastDate]
 */

/**
 * @typedef {Object} ReadingsIndexManifest
 * @property {Record<string, YearManifestEntry>} [years]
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
 * Tuple list mapping English UI labels to flattened reading property keys:
 * `[readingLabel, psalmLabel, readingKey, readingTextKey, psalmKey, psalmTextKey]`
 *
 * @type {Array<[string, string, string, string, string, string]>}
 */
const READING_SLOTS = [
  [
    "Reading I",
    "Responsorial Psalm",
    "firstReading",
    "firstReadingText",
    "psalm",
    "psalmText",
  ],
  [
    "Reading II",
    "Responsorial Psalm II",
    "secondReading",
    "secondReadingText",
    "secondPsalm",
    "secondPsalmText",
  ],
  [
    "Reading III",
    "Responsorial Psalm III",
    "thirdReading",
    "thirdReadingText",
    "thirdPsalm",
    "thirdPsalmText",
  ],
  [
    "Reading IV",
    "Responsorial Psalm IV",
    "fourthReading",
    "fourthReadingText",
    "fourthPsalm",
    "fourthPsalmText",
  ],
  [
    "Reading V",
    "Responsorial Psalm V",
    "fifthReading",
    "fifthReadingText",
    "fifthPsalm",
    "fifthPsalmText",
  ],
  [
    "Reading VI",
    "Responsorial Psalm VI",
    "sixthReading",
    "sixthReadingText",
    "sixthPsalm",
    "sixthPsalmText",
  ],
  [
    "Reading VII",
    "Responsorial Psalm VII",
    "seventhReading",
    "seventhReadingText",
    "seventhPsalm",
    "seventhPsalmText",
  ],
];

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
 * Returns true when `value` is a non-empty string.
 *
 * @param {unknown} value
 * @returns {value is string}
 */
function hasText(value) {
  return typeof value === "string" && value.length > 0;
}

/**
 * Renders a collapsible full-text reading block when text content is present.
 *
 * @param {string | undefined} text
 * @param {string} label
 * @returns {string}
 */
function renderCollapsibleText(text, label) {
  if (!hasText(text)) {
    return "";
  }

  return `<details class="reading-details"><summary>${escapeHtml(label)}</summary><div class="reading-block">${escapeHtml(text)}</div></details>`;
}

/**
 * Renders one Mass's `readings` block (supporting nested `additionalReadings` and `*Text` fields).
 *
 * @param {ReadingsContent} readings
 * @returns {string}
 */
function renderReadingsBlock(readings) {
  /** @type {Record<string, unknown>} */
  const flat = { ...readings, ...(readings.additionalReadings ?? {}) };

  /** @type {string} */
  const readingsHtml = READING_SLOTS.map(
    ([rLabel, pLabel, rKey, rtKey, pKey, ptKey]) => {
      let chunk = "";
      if (hasText(flat[rKey])) {
        chunk += `<p><strong>${rLabel}:</strong> ${escapeHtml(flat[rKey])}</p>`;
      }
      if (hasText(flat[rtKey])) {
        chunk += renderCollapsibleText(flat[rtKey], `Read ${rLabel}`);
      }
      if (hasText(flat[pKey])) {
        chunk += `<p><strong>${pLabel}:</strong> ${escapeHtml(flat[pKey])}</p>`;
      }
      if (hasText(flat[ptKey])) {
        chunk += `<div class="psalm-block">${escapeHtml(flat[ptKey])}</div>`;
      }
      return chunk;
    },
  ).join("");

  const epistleHtml = hasText(flat.epistle)
    ? `<p><strong>Epistle:</strong> ${escapeHtml(flat.epistle)}</p>${renderCollapsibleText(hasText(flat.epistleText) ? flat.epistleText : undefined, "Read Epistle")}`
    : "";

  const acclHtml =
    hasText(flat.gospelAcclamation) || hasText(flat.gospelAcclamationText)
      ? `<p><strong>Gospel Acclamation${hasText(flat.gospelAcclamation) ? ` (${escapeHtml(flat.gospelAcclamation)})` : ""}:</strong></p><div class="psalm-block">${escapeHtml(flat.gospelAcclamationText ?? "")}</div>`
      : "";

  const gospelHtml = `
    <p><strong>Gospel:</strong> ${escapeHtml(flat.gospel ?? "—")}</p>
    ${renderCollapsibleText(hasText(flat.gospelText) ? flat.gospelText : undefined, "Read Gospel")}
  `;

  return `${readingsHtml}${epistleHtml}${acclHtml}${gospelHtml}`;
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
  if (!hasText(val)) {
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
    const r = data.readings ?? {};
    const additionalMassesHtml = (data.additionalMasses ?? [])
      .map(
        (mass) => `
          <details class="reading-details additional-mass">
            <summary>${escapeHtml(mass.name)}</summary>
            <div class="additional-mass-body">${renderReadingsBlock(mass.readings ?? {})}</div>
          </details>
        `,
      )
      .join("");

    const subtitleParts = [];
    if (hasText(data.title)) subtitleParts.push(escapeHtml(data.title));
    if (hasText(data.lectionary))
      subtitleParts.push(`Lectionary: ${escapeHtml(data.lectionary)}`);

    const verifyHtml = hasText(data.sourceLink)
      ? `<p><a href="${escapeHtml(data.sourceLink)}" target="_blank" rel="noopener">Verify on USCCB</a></p>`
      : "";

    cardEl.innerHTML = `
        <h3>${escapeHtml(data.date)} &mdash; ${escapeHtml(data.season)}</h3>
        ${subtitleParts.length > 0 ? `<p><em>${subtitleParts.join(" &middot; ")}</em></p>` : ""}
        ${renderReadingsBlock(r)}
        ${additionalMassesHtml}
        ${verifyHtml}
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
    /** @type {Response} */
    const res = await fetch("./readings/index.json");
    if (!res.ok) {
      throw new Error(`HTTP ${res.status}`);
    }
    /** @type {ReadingsIndexManifest} */
    const manifest = await res.json();
    /** @type {YearManifestEntry[]} */
    const yearEntries = Object.values(manifest.years ?? {});
    /** @type {string[]} */
    const firstDates = yearEntries
      .map((y) => y.firstDate)
      .filter(hasText)
      .sort();
    /** @type {string[]} */
    const lastDates = yearEntries
      .map((y) => y.lastDate)
      .filter(hasText)
      .sort();

    if (firstDates.length > 0 && lastDates.length > 0) {
      /** @type {string} */
      const minDate = firstDates[0];
      /** @type {string} */
      const maxDate = lastDates[lastDates.length - 1];
      dateInput.min = minDate;
      dateInput.max = maxDate;

      if (dateRangeEl !== null) {
        dateRangeEl.textContent = `${formatDisplayDate(minDate)} to ${formatDisplayDate(maxDate)}`;
      }

      // Clamp initial selection into the available range if today is outside it.
      if (dateInput.value < minDate) {
        dateInput.value = minDate;
      }
      if (dateInput.value > maxDate) {
        dateInput.value = maxDate;
      }
    } else if (dateRangeEl !== null) {
      dateRangeEl.textContent = "No readings published yet";
    }
  } catch {
    if (dateRangeEl !== null) {
      dateRangeEl.textContent = "01-29-2025 onward";
    }
  }
}

dateInput.value = getTodayLocalDate();
fetchBtn.addEventListener("click", loadReadings);
loadDateRange().then(loadReadings);
