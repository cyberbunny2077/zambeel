"use strict";
/* Invented example data. No person, company or document in it is real.
 *
 * The objects have the same names and fields as in the Python core:
 *   Document  filename, text, pages[{number, start}], headings[{text, start}], warnings
 *   Original  path, modified (seconds since 1970), fingerprint
 *   Citation  text, match, start, end, negative, unclear_dash
 *   Answer    status, text, guess, citations, language
 * Offsets count characters like Python does (code points), not like JavaScript.
 * Fields that the core does not have yet are marked with "WISH".
 */
window.ZAMBEEL_DATA = (() => {
  const seconds = (...date) => new Date(...date).getTime() / 1000;
  const documents = {};

  /* Lines are strings, {heading: "..."} or {page: number}. */
  function addDocument(id, { lines, originals, ...rest }) {
    const pages = [];
    const headings = [];
    let text = "";
    let length = 0;
    for (const line of lines) {
      if (line.page) {
        pages.push({ number: line.page, start: length });
        continue;
      }
      if (line.heading) headings.push({ text: line.heading, start: length });
      const content = `${line.heading ?? line}\n`;
      text += content;
      length += Array.from(content).length;
    }
    documents[id] = {
      id, text, pages, headings, warnings: [], details: [], kind: "letter", workspace: "home", ...rest,
      originals: originals.map(([path, modified]) => ({ path, modified, fingerprint: id })),
    };
  }

  function cite(id, text, { negative = [], unclear_dash = false } = {}) {
    const whole = documents[id].text;
    const position = whole.indexOf(text);
    if (position < 0) throw new Error(`Quote not found in ${id}: ${text}`);
    const start = Array.from(whole.slice(0, position)).length;
    return { text, match: { document: id }, start, end: start + Array.from(text).length, negative, unclear_dash };
  }
  const invented = (text) => ({ text, match: null, start: 0, end: 0, negative: [], unclear_dash: false });

  addDocument("warranty", {
    filename: "washing_machine_warranty.pdf",
    kind: "warranty",
    originals: [
      ["/home/robin/Documents/Household/washing_machine_warranty.pdf", seconds(2025, 2, 14, 18, 20)],
      ["/home/robin/Downloads/washing_machine_warranty.pdf", seconds(2025, 2, 14, 18, 2)],
    ],
    details: [["product", "Brookwell W7 washing machine"], ["date", "2025-03-12"], ["price", "549.00 €"]],
    lines: [
      { page: 1 },
      { heading: "Warranty for your Brookwell W7" },
      "Thank you for choosing a Brookwell washing machine.",
      "This booklet explains what we repair, for how long, and what you need to do.",
      "Date of purchase: 12 March 2025",
      "Price: 549.00 €",
      { page: 2 },
      { heading: "1. How long the warranty lasts" },
      "The warranty for the whole machine lasts 2 years from the date of purchase.",
      "The warranty for the motor lasts 10 years from the date of purchase.",
      "Seals and hoses are covered for 1 year.",
      { heading: "2. What is not covered" },
      "Damage caused by limescale, frost or moving the machine is not covered.",
      { page: 3 },
      { heading: "3. How to ask for a repair" },
      "Keep the receipt. Describe the problem in a short letter, and add the serial number from the inside of the door.",
      "A technician visits you within 7 working days.",
    ],
  });

  const gardenRules = (year, start, water) => [
    { heading: `Garden rules ${year}` },
    "Allotment club Sunny Hollow 🌻",
    { heading: "1. Quiet time" },
    `Please do not mow or drill between ${start} and 15:00.`,
    "On Sundays, the quiet time lasts all day.",
    { heading: "2. Water" },
    `The water is turned on in ${water}.`,
    "Please close the tap by the gate when you leave.",
    { heading: "3. Hedges" },
    "Hedges can be up to 1.25 metres high.",
  ];
  addDocument("garden2025", {
    filename: "garden_rules_2025.docx",
    kind: "rules",
    originals: [["/home/robin/Documents/Garden/2025/garden_rules_2025.docx", seconds(2025, 1, 3, 9, 12)]],
    details: [["sender", "Sunny Hollow"], ["year", "2025"]],
    lines: gardenRules(2025, "12:00", "April"),
  });
  addDocument("garden2024", {
    filename: "garden_rules_2024.docx",
    kind: "rules",
    originals: [["/home/robin/Documents/Garden/2024/garden_rules_2024.docx", seconds(2024, 0, 22, 17, 45)]],
    details: [["sender", "Sunny Hollow"], ["year", "2024"]],
    lines: gardenRules(2024, "13:00", "March"),
  });

  addDocument("choirLetter", {
    filename: "choir_trip_letter.docx",
    originals: [["/home/robin/Documents/Choir/choir_trip_letter.docx", seconds(2026, 4, 3, 20, 5)]],
    details: [["sender", "Harbour Choir"], ["price", "85 €"]],
    warnings: [
      // WISH: "code" and "count", so that the app can translate a warning.
      { text: "contains a chart that cannot be read yet", code: "charts", count: 1 },
      { text: "contains comments that were not read", code: "comments" },
    ],
    lines: [
      { heading: "Our choir trip to the lake" },
      "Dear singers,",
      "The trip costs 85 € per person, with breakfast and the boat.",
      "The bus leaves at 8:00 from the car park behind the school.",
      { heading: "How to pay" },
      "Pay here (https://example.com/choir-trip) or bring the money to the next rehearsal.",
      "Please pay by 29 May.",
    ],
  });
  addDocument("choirPlan", {
    filename: "choir_trip_plan.docx",
    kind: "plan",
    originals: [["/home/robin/Documents/Choir/choir_trip_plan.docx", seconds(2026, 4, 11, 8, 40)]],
    details: [["sender", "Harbour Choir"]],
    lines: [
      { heading: "Plan for the day" },
      "The bus leaves at 8:30 from the car park behind the school.",
      "11:00 Boat to the island",
      "13:00 Picnic, everybody brings something",
      "16:00 Concert in the small chapel",
    ],
  });

  addDocument("cabin", {
    filename: "cabin_booking.docx",
    kind: "booking",
    originals: [["/home/robin/Documents/Holidays/cabin_booking.docx", seconds(2026, 5, 18, 21, 30)]],
    details: [["sender", "Lakeside Cabins"], ["date", "2026-08-08"]],
    warnings: [{ text: "contains unreadable characters, marked with \uFFFD", code: "unreadable" }],
    lines: [
      { heading: "Your cabin by the lake" },
      "Arrival: Saturday, 8 August 2026, from 15:00",
      "Departure: Saturday, 15 August 2026, until 10:00",
      { heading: "Getting in" },
      "The key is in the small box next to the door.",
      "The code for the box is \uFFFD.",
      "Please put the key back when you leave.",
      { heading: "Good to know" },
      // This checks that text from documents never becomes part of the page.
      "The name of the Wi-Fi is <b>Lakeside</b> & Friends.",
      "Firewood is behind the cabin.",
    ],
  });

  addDocument("bike", {
    filename: "fahrradleasing_vertrag.pdf",
    kind: "contract",
    originals: [["/home/robin/Documents/Verträge/fahrradleasing_vertrag.pdf", seconds(2025, 8, 2, 12, 0)]],
    details: [["product", "Lastenrad Modell Möwe"], ["date", "2025-09-01"]],
    warnings: [
      { text: "unreadable characters, marked with \uFFFD, on pages: 1", code: "unreadablePages", pages: "1" },
    ],
    lines: [
      { page: 1 },
      { heading: "Leasingvertrag für ein Lastenrad" },
      "Leasinggeber: Radhaus Möwe, Leasingnehmer: Robin Beispiel",
      { heading: "§ 1 Laufzeit" },
      "Der Vertrag beginnt am 1. September 2025 und läuft 36 Monate.",
      { heading: "§ 2 Rate" },
      "Die monatliche Rate beträgt \uFFFD Euro.",
      "Alle zwölf Raten eines Jahres ergeben zusammen 468,00 Euro.",
      { page: 2 },
      { heading: "§ 3 Wartung" },
      "Eine Wartung pro Jahr ist in der Rate enthalten.",
    ],
  });

  addDocument("energy", {
    filename: "energy_statement_2025.pdf",
    kind: "bill",
    originals: [["/home/robin/Documents/Household/energy_statement_2025.pdf", seconds(2026, 0, 19, 7, 55)]],
    details: [["sender", "Brightwater Energy"], ["year", "2025"], ["price", "-84.50 €"]],
    lines: [
      { page: 1 },
      { heading: "Your energy statement for 2025" },
      "Used: 1,940 kWh",
      "Costs for the year: 715.50 €",
      "Your payments: 800.00 €",
      "Balance: -84.50 €",
      "A negative balance is money that you get back.",
    ],
  });

  addDocument("choirAccount", {
    filename: "choir_account.docx",
    kind: "bill",
    originals: [["/home/robin/Documents/Choir/choir_account.docx", seconds(2026, 1, 10, 19, 15)]],
    details: [["sender", "Harbour Choir"]],
    lines: [
      { heading: "Choir account, end of January" },
      "Fees from members: 340.00 €",
      "Balance - 120.00 €",
    ],
  });

  /* WISH: the core cannot read pictures yet. "picture" names the drawing in app.js,
   * and the text is what a local model would write about it. */
  addDocument("gardenPlan", {
    filename: "garden_plan.png",
    kind: "picture",
    picture: "garden",
    originals: [["/home/robin/Documents/Garden/garden_plan.png", seconds(2025, 1, 3, 9, 20)]],
    lines: [
      "A plan of a garden with a gate, a tap and a shed.",
      "The tap is to the left of the gate.",
    ],
  });

  /* WISH: a file that was dropped into a chat. "stored" is false until
   * the user says so. All other files are stored. */
  addDocument("bikeRepair", {
    filename: "bike_repair_bill.pdf",
    kind: "bill",
    stored: false,
    originals: [["/home/robin/Downloads/bike_repair_bill.pdf", seconds(2026, 5, 20, 16, 10)]],
    details: [["sender", "Spoke & Chain"], ["price", "64.00 €"]],
    lines: [
      { page: 1 },
      { heading: "Bill for your bike repair" },
      "New brake pads and one new tyre.",
      "Total: 64.00 €",
    ],
  });

  addDocument("insurance", {
    filename: "insurance_robin_beispiel.pdf",
    kind: "contract",
    originals: [["/home/robin/Documents/Household/insurance_robin_beispiel.pdf", seconds(2025, 3, 2, 10, 0)]],
    details: [["sender", "Lanternhouse Insurance"]],
    lines: [
      { page: 1 },
      { heading: "Your home insurance" },
      "Insured person: Robin Beispiel, 12 Harbour Lane, 00000 Exampletown",
      "Contract number: HX-0000-1234",
      "Broken windows are covered up to 1,500 euros per year.",
      "Please report damage within 7 days to Mira Muster, phone 0000 555 0199.",
    ],
  });

  /* Dropped into "home", with exactly the same text as a file in "work". */
  addDocument("travelRulesCopy", {
    filename: "travel_rules.docx",
    kind: "rules",
    stored: false,
    originals: [["/home/robin/Downloads/travel_rules.docx", seconds(2026, 2, 4, 14, 30)]],
    lines: [{ heading: "Travel rules" }, "Please hand in receipts within 30 days."],
  });

  /* A newer version of a stored file, also dropped into a chat. */
  addDocument("choirPlanNew", {
    filename: "choir_trip_plan.docx",
    kind: "plan",
    stored: false,
    originals: [["/home/robin/Downloads/choir_trip_plan.docx", seconds(2026, 4, 19, 10, 5)]],
    details: [["sender", "Harbour Choir"]],
    lines: [
      { heading: "Plan for the day" },
      "The bus leaves at 8:45 from the car park behind the school.",
      "11:00 Boat to the island",
      "13:00 Picnic, everybody brings something",
      "16:00 Concert in the small chapel",
    ],
  });

  /* Other workspaces. They appear in "home" only with permission, and the other way round. */
  addDocument("jobContract", {
    workspace: "work",
    filename: "job_contract.pdf",
    kind: "contract",
    originals: [["/home/robin/Work/Contracts/job_contract.pdf", seconds(2024, 7, 28, 11, 0)]],
    details: [["sender", "Paperlane Studio"], ["date", "2024-09-01"]],
    lines: [
      { page: 1 },
      { heading: "Employment contract" },
      "The work starts on 1 September 2024.",
      { heading: "§ 4 Holidays" },
      "The employee has 28 days of holiday per year.",
    ],
  });
  addDocument("travelRules", {
    workspace: "work",
    filename: "travel_rules.docx",
    kind: "rules",
    originals: [["/home/robin/Work/Rules/travel_rules.docx", seconds(2026, 2, 4, 14, 30)]],
    details: [["sender", "Paperlane Studio"]],
    lines: [{ heading: "Travel rules" }, "Please hand in receipts within 30 days."],
  });
  addDocument("timetable", {
    workspace: "school",
    filename: "evening_course_timetable.docx",
    kind: "plan",
    originals: [["/home/robin/School/Spanish/evening_course_timetable.docx", seconds(2026, 8, 7, 18, 0)]],
    details: [["year", "2026"]],
    lines: [{ heading: "Evening course: Spanish" }, "Lessons are on Tuesdays from 18:30 to 20:00."],
  });

  /* What the command line puts together for one question. */
  function result(answer, { similar = [], files = [], lost_minus = [] } = {}) {
    const cited = answer.citations.filter((c) => c.match).map((c) => c.match.document);
    const all = [...new Set([...cited, ...files, ...similar])];
    return {
      answer, similar, lost_minus,
      warnings: all.flatMap((id) => documents[id].warnings.map((warning) => ({ document: id, ...warning }))),
    };
  }
  const answered = (text, citations, language = "en") => ({ status: "answered", text, guess: "", citations, language });
  const NO_ANSWER = {
    en: "I don't know. The stored documents do not answer this question.",
    de: "Ich weiß es nicht. Die gespeicherten Dokumente beantworten diese Frage nicht.",
  };
  const refused = (language = "en") => ({ status: "refused", text: NO_ANSWER[language], guess: "", citations: [], language });

  /* The answer in a workspace that does not have the documents. It must not hint at another one. */
  const refuse = (language) => ({ id: "refused", ...result(refused(language)) });

  const chats = [
    {
      id: "source", label: "normal",
      question: "How long is the warranty on the washing machine motor?",
      ...result(answered(
        "The warranty for the motor lasts 10 years from the day you bought it.",
        [cite("warranty", "The warranty for the motor lasts 10 years from the date of purchase.")],
      )),
    },
    {
      id: "conflict", label: "conflict",
      question: "When does the bus for the choir trip leave?",
      ...result(answered(
        "The bus leaves at 8:30, according to the plan. The letter says 8:00. No year is given, so only the date of the files decided: the plan was changed last.",
        [
          cite("choirPlan", "The bus leaves at 8:30 from the car park behind the school."),
          cite("choirLetter", "The bus leaves at 8:00 from the car park behind the school."),
        ],
      )),
    },
    {
      id: "versions", label: "versions",
      question: "What changed about the quiet time in the garden rules?",
      ...result(answered(
        "In 2025, the quiet time starts at 12:00. In 2024, it started at 13:00. Both end at 15:00.",
        [
          cite("garden2025", "Please do not mow or drill between 12:00 and 15:00."),
          cite("garden2024", "Please do not mow or drill between 13:00 and 15:00."),
        ],
      )),
    },
    {
      id: "unreadable", label: "unreadable",
      question: "What is the code for the key box at the cabin?",
      ...result({
        status: "unreadable", text: "The place with the answer was found, but it cannot be read.", guess: "",
        citations: [cite("cabin", "The code for the box is \uFFFD.")], language: "en",
      }),
    },
    {
      id: "guess", label: "guess",
      question: "Wie hoch ist die monatliche Rate für das Lastenrad?",
      ...result({
        status: "unreadable", text: "Die Stelle mit der Antwort wurde gefunden, ist aber nicht lesbar.",
        guess: "Vielleicht 39 Euro. Alle zwölf Raten eines Jahres ergeben zusammen 468 Euro, und 468 geteilt durch 12 ist 39.",
        citations: [
          cite("bike", "Die monatliche Rate beträgt \uFFFD Euro."),
          cite("bike", "Alle zwölf Raten eines Jahres ergeben zusammen 468,00 Euro."),
        ],
        language: "de",
      }),
    },
    {
      id: "unknown", label: "unknown",
      question: "When is my next dentist appointment?",
      ...result(refused(), { files: ["choirLetter"] }),
    },
    {
      id: "others", label: "others",
      question: "How many days of holiday do I have?",
      ...result(refused()),
    },
    {
      id: "sanitize", label: "sanitize",
      question: "I am Robin Beispiel. My window is broken, does the insurance pay 900 euros?",
      ...result(answered("Yes. Broken windows are covered up to 1,500 euros per year. Report the damage to Mira Muster within 7 days.", [
        cite("insurance", "Broken windows are covered up to 1,500 euros per year."),
        cite("insurance", "Please report damage within 7 days to Mira Muster, phone 0000 555 0199."),
      ])),
      // WISH: what would be sent, and what a local model found in it.
      review: {
        passages: [
          "insurance_robin_beispiel.pdf: Insured person: Robin Beispiel, 12 Harbour Lane, 00000 Exampletown",
          "insurance_robin_beispiel.pdf: Contract number: HX-0000-1234",
          "insurance_robin_beispiel.pdf: Broken windows are covered up to 1,500 euros per year.",
          "insurance_robin_beispiel.pdf: Please report damage within 7 days to Mira Muster, phone 0000 555 0199.",
        ],
        files: ["insurance"], // Their date and start are sent too.
        found: [
          ["file", "insurance_robin_beispiel.pdf"], ["name", "Robin Beispiel"], ["name", "Mira Muster"],
          ["address", "12 Harbour Lane, 00000 Exampletown"], ["number", "HX-0000-1234"], ["phone", "0000 555 0199"],
        ],
        // Places in the picture. The alarm code is missing on purpose: a model can overlook something.
        covers: [{ x: 14, y: 48, width: 130, height: 22 }, { x: 14, y: 74, width: 170, height: 22 }, { x: 14, y: 100, width: 130, height: 22 }],
      },
    },
    {
      id: "warning", label: "warning",
      question: "How much does the choir trip cost?",
      ...result(answered(
        "The trip costs 85 euros per person, with breakfast and the boat.",
        [cite("choirLetter", "The trip costs 85 € per person, with breakfast and the boat.")],
      )),
    },
    {
      id: "proof", label: "proof",
      question: "What is the balance on my energy statement?",
      ...result(answered(
        "The balance is 84.50 euros. It is paid in February.",
        [cite("energy", "Balance: -84.50 €", { negative: ["84.50"] }), invented("The balance is paid in February.")],
      ), { lost_minus: ["84.50"] }),
    },
    {
      id: "dash", label: "dash",
      question: "What is the balance of the choir account?",
      ...result(answered(
        "The file says “Balance - 120.00 €”. It is not clear if this is minus 120 euros.",
        [cite("choirAccount", "Balance - 120.00 €", { unclear_dash: true })],
      )),
    },
    {
      id: "picture", label: "picture",
      question: "Where is the tap in the garden?",
      ...result(answered(
        "The tap is to the left of the gate.",
        [cite("gardenPlan", "The tap is to the left of the gate.")],
      )),
    },
    {
      id: "dropped", label: "dropped", attached: ["bikeRepair"],
      question: "How much was the bike repair?",
      ...result(answered("The bike repair cost 64 euros.", [cite("bikeRepair", "Total: 64.00 €")])),
    },
    {
      id: "similar", label: "similar",
      question: "How high can my hedge be in 2025?",
      ...result(answered(
        "In 2025, your hedge can be up to 1.25 metres high.",
        [cite("garden2025", "Hedges can be up to 1.25 metres high.")],
      ), { similar: ["garden2024"] }),
    },
    {
      id: "unsupported", label: "unsupported",
      question: "Hoe laat vertrekt de bus?",
      ...result({
        status: "unsupported",
        text: "Sorry, this language is not supported yet. Please ask in another language, preferably English.",
        guess: "", citations: [], language: "en",
      }),
    },
    {
      id: "work", label: "work", workspace: "work",
      question: "How many days of holiday do I have?",
      ...result(answered("You have 28 days of holiday per year.", [cite("jobContract", "The employee has 28 days of holiday per year.")])),
    },
    { id: "waiting", label: "waiting", question: "When is the water in the garden turned on?", waiting: true },
  ];

  /* Everything below is a WISH: the core has no inbox, kinds, folders or workspaces yet.
   * "auto" is the folder that Zambeel would choose ("autoKind" if it is named after a kind), "skip" the one suggested by the file name. */
  const inbox = [
    { id: "photo", type: "person", file: "bike_tour_2025.jpg", auto: "Pictures / Bicycles", skip: "Pictures / Bike tour 2025" },
    { id: "code", type: "unreadable", document: "cabin", places: 1, quote: cite("cabin", "The code for the box is \uFFFD.") },
    { id: "ledger", type: "unreadable", file: "old_ledger_scan.pdf", places: 1240 },
    { id: "kind", type: "kind", file: "scan_0007.pdf", choices: ["bill", "warranty", "letter"], autoKind: "bill" },
    { id: "mismatch", type: "mismatch", file: "account_january.pdf", current: "Insurance", auto: "Bank statements" },
  ].map((item) => ({ workspace: "home", ...item }));
  // The prototype never uses real files. These take their place, one after the other.
  const droppedFiles = [
    { kind: "new", document: "bikeRepair", name: "bike_repair_bill.pdf" },
    { kind: "same", document: "garden2025", name: "garden_rules_2025 (1).docx", path: "/home/robin/Downloads/garden_rules_2025 (1).docx" },
    { kind: "newer", document: "choirPlanNew", older: "choirPlan", name: "choir_trip_plan.docx", before: "8:30", now: "8:45" },
    { kind: "unusable", name: "holiday_video.mp4" },
    { kind: "new", document: "travelRulesCopy", name: "travel_rules.docx" },
  ];
  const newFiles = [
    { id: "ticket", workspace: "home", file: "concert_ticket.pdf", target: "Choir" },
    { id: "tax", workspace: "home", file: "tax_letter.pdf", target: null }, // Still being read.
  ];
  /* mode "link": only read the folders. mode "import": copy the files and sort the copies. */
  const workspaces = [
    { id: "home", mode: "import", folders: ["/home/robin/Documents", "/home/robin/Downloads"] },
    { id: "work", mode: "link", folders: ["/home/robin/Work"] },
    { id: "school", mode: "link", folders: ["/home/robin/School"] },
  ];

  return { documents, chats, inbox, newFiles, droppedFiles, workspaces, refuse };
})();
