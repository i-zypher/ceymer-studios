// Ceymer lead links: fills in an exact Google Maps link for each lead in the
// "Ceymer Leads" sheet. It looks up each business with Places API Text Search
// asking ONLY for the place ID (the "IDs Only" request, which Google doesn't
// bill), and stores just that ID plus a Maps link built from it. Place IDs are
// the one piece of Places data Google allows us to keep.
import { GoogleAuth } from "google-auth-library";

const SHEET_ID = (process.env.SHEET_ID || "").trim();
const API_KEY = (process.env.PLACES_API_KEY || "").trim();
const TAB = "Leads";
if (!SHEET_ID || !API_KEY) throw new Error("SHEET_ID and PLACES_API_KEY are required");

const auth = new GoogleAuth({ scopes: ["https://www.googleapis.com/auth/spreadsheets"] });
const SHEETS = `https://sheets.googleapis.com/v4/spreadsheets/${SHEET_ID}`;

async function sheets(path, opts = {}) {
  const client = await auth.getClient();
  const res = await client.request({ url: `${SHEETS}${path}`, ...opts });
  return res.data;
}

const colLetter = (i) => {
  let s = "";
  for (i += 1; i > 0; i = Math.floor((i - 1) / 26)) s = String.fromCharCode(65 + ((i - 1) % 26)) + s;
  return s;
};

async function findPlaceId(name, address) {
  const res = await fetch("https://places.googleapis.com/v1/places:searchText", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-Goog-Api-Key": API_KEY,
      "X-Goog-FieldMask": "places.id", // IDs only: keeps the request free and the data storable
    },
    body: JSON.stringify({
      textQuery: `${name} ${address}`,
      maxResultCount: 1,
      // Keep matches near Pittsburgh
      locationBias: { circle: { center: { latitude: 40.4406, longitude: -79.9959 }, radius: 50000 } },
    }),
  });
  if (!res.ok) throw new Error(`Places ${res.status}: ${await res.text()}`);
  const data = await res.json();
  return data.places?.[0]?.id || "";
}

const mapsLink = (name, placeId) =>
  `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(name)}&query_place_id=${placeId}`;

async function main() {
  const { values = [] } = await sheets(`/values/${encodeURIComponent(TAB)}`);
  if (values.length < 2) return console.log("No leads yet.");
  const header = values[0].map((h) => String(h).trim());

  // Find (or add) the columns we use
  const updates = [];
  const col = (name) => {
    let i = header.indexOf(name);
    if (i === -1) {
      i = header.length;
      header.push(name);
      updates.push({ range: `${TAB}!${colLetter(i)}1`, values: [[name]] });
    }
    return i;
  };
  const nameCol = header.indexOf("Business");
  const addrCol = header.indexOf("Address");
  if (nameCol === -1 || addrCol === -1) throw new Error("Leads tab needs Business and Address columns");
  const linkCol = col("Maps Link");
  const idCol = col("Place ID");

  let filled = 0, missed = 0;
  for (let r = 1; r < values.length; r++) {
    const row = values[r];
    const name = (row[nameCol] || "").trim();
    if (!name || (row[idCol] || "").trim()) continue; // empty row or already done
    const placeId = await findPlaceId(name, row[addrCol] || "");
    if (!placeId) {
      missed++;
      updates.push({ range: `${TAB}!${colLetter(idCol)}${r + 1}`, values: [["not found"]] });
      continue;
    }
    updates.push(
      { range: `${TAB}!${colLetter(linkCol)}${r + 1}`, values: [[mapsLink(name, placeId)]] },
      { range: `${TAB}!${colLetter(idCol)}${r + 1}`, values: [[placeId]] },
    );
    filled++;
  }

  if (updates.length) {
    await sheets(`/values:batchUpdate`, {
      method: "POST",
      data: { valueInputOption: "RAW", data: updates },
    });
  }
  console.log(`Linked ${filled} leads, ${missed} not found.`);
}

main().catch((e) => { console.error(e); process.exit(1); });
