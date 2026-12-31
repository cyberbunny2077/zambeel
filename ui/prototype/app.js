"use strict";
/* The prototype of the Zambeel desktop app.
 *
 * Every function that starts with a capital letter is a component: it gets data and
 * returns an element, so each can become one Svelte file later. Text is only ever added
 * as text ("el" has no way to add HTML), because documents are untrusted.
 */
(() => {
  const { documents, chats, inbox, newFiles, droppedFiles, workspaces, refuse } = window.ZAMBEEL_DATA;
  const TEXTS = window.ZAMBEEL_TEXTS;
  const WAITING_TIME = 4000;
  const READING_TIME = 2000;
  const UNREADABLE = "\uFFFD";
  const narrow = matchMedia("(max-width: 1080px)"); // The same width as in styles.css.
  const drawer = matchMedia("(max-width: 820px)");
  const darkSystem = matchMedia("(prefers-color-scheme: dark)");

  /* ---------- State ---------- */

  /** A check before something is sent. "items" are the texts that are replaced. */
  const startReview = ({ passages, files, found, covers }) => ({
    passages, files, covers: covers.map((cover) => ({ ...cover })), withPicture: true, cleaned: false,
    items: found.map(([kind, text]) => ({ kind, text, hidden: true })),
  });

  const memory = {
    // Some browsers do not allow this for local files. Then a choice lasts until reload.
    get(name) { try { return localStorage.getItem(`zambeel.${name}`); } catch { return null; } },
    set(name, value) { try { localStorage.setItem(`zambeel.${name}`, value); } catch { /* not kept */ } },
  };
  const address = new URLSearchParams(location.search);
  const state = {
    language: memory.get("language") ?? (navigator.language.startsWith("de") ? "de" : "en"),
    // compare.html gives the colours in the address, to show them side by side.
    theme: address.get("theme") ?? memory.get("theme") ?? "system",
    palette: address.get("palette") ?? memory.get("palette") ?? "blue",
    sanitize: "show", // Or "auto": sanitize without showing the result first.
    searchOthers: "ask", // Or "always": look into other workspaces without asking.
    online: "never",
    onlineUntil: new Map(), // For each chat, the time when its permission to go online ends.
    model: "qwen3.5:9b",
    workspaces: workspaces.map((one) => ({ ...one })),
    workspace: null, // Set below.
    chatsOfOthers: {}, // The open "New question" of each other workspace.
    openFolders: new Set(),
    sorted: [], // What Zambeel sorted alone: {item, folder}
    inbox: [...inbox],
    newFiles: [...newFiles],
    view: { name: "chat", id: "new" },
    turns: Object.fromEntries(chats.map((chat) => [chat.id, [{ question: chat.question, result: chat.waiting || chat.review ? null : chat, review: chat.review && startReview(chat.review) }]])),
    drafts: {}, // One for each chat.
    search: "",
    viewer: null, // {document, citations, index, opener}
    menuOpen: false,
    setup: { step: 0, places: new Set(["documents"]), mode: "import", online: "never" },
  };
  state.turns.new = [];
  state.attached = { new: [], ...Object.fromEntries(chats.map((chat) => [chat.id,
    droppedFiles.filter((file) => chat.attached?.includes(file.document)).map((source) => ({ source, ready: true }))])) };
  state.workspace = state.workspaces[0];
  if (!TEXTS[state.language]) state.language = "en";
  if (!Object.hasOwn(TEXTS.en.palettes, state.palette)) state.palette = "blue";
  if (!Object.hasOwn(TEXTS.en.themes, state.theme)) state.theme = "system";

  /* ---------- Small helpers ---------- */

  /** Return a text of the app in its current language. */
  function t(key, values = {}) {
    let text = key.split(".").reduce((part, name) => part?.[name], TEXTS[state.language]);
    if (text === undefined) throw new Error(`Missing text: ${key}`);
    if (typeof text.other === "string") text = values.n === 1 ? text.one : text.other;
    if (typeof text !== "string") return text;
    return text.replace(/\{(\w+)\}/g, (_, name) => values[name]);
  }

  /** Create an element. Strings become text, never HTML. */
  function el(tag, properties = {}, ...children) {
    const element = document.createElement(tag);
    for (const [name, value] of Object.entries(properties)) {
      if (value === undefined || value === null || value === false) continue;
      if (name.startsWith("on")) element.addEventListener(name.slice(2), value);
      else if (name === "value" || name === "checked") element[name] = value;
      else element.setAttribute(name, value === true ? "" : value);
    }
    element.append(...children.flat(Infinity).filter((child) => child || child === 0));
    return element;
  }

  const ICONS = {
    bag: "M8 8c-3 2-5 5-5 8.5C3 20 6 21 12 21s9-1 9-4.5C21 13 19 10 16 8M8 8h8M8 8 6.5 3.5c2 1 3.5 1 5.5 0 2 1 3.5 1 5.5 0L16 8M10 12.5c1.2 1 2.8 1 4 0",
    plus: "M12 5v14M5 12h14",
    folder: "M3 6h6l2 2.5h10V19H3z",
    book: "M5 4h11a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3zM5 17a3 3 0 0 1 3-3h11M9 8h6",
    tray: "M4 13 6.5 5h11L20 13v6H4zM4 13h5a3 3 0 0 0 6 0h5",
    gear: "M4 7h9M17 7h3M4 17h3M11 17h9M15 5v4M9 15v4",
    file: "M6 3h8l4 4v14H6zM14 3v4h4M9 12h6M9 16h6",
    menu: "M4 7h16M4 12h16M4 17h16",
    close: "M6 6l12 12M18 6 6 18",
    send: "M12 19V5M6 11l6-6 6 6",
    stop: "M7 7h10v10H7z",
    sun: "M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M18.7 5.3l-1.4 1.4M6.7 17.3l-1.4 1.4",
    moon: "M19 14.5A8 8 0 0 1 9.5 5a8 8 0 1 0 9.5 9.5z",
    warning: "M12 4 2.8 20h18.4zM12 10v4.5M12 17.3v.2",
    question: "M9 9a3 3 0 1 1 4.5 2.6c-1 .6-1.5 1.2-1.5 2.4M12 17.3v.2",
    left: "M14 6l-6 6 6 6", right: "M10 6l6 6-6 6",
    lock: "M6 11h12v9H6zM8.5 11V8a3.5 3.5 0 0 1 7 0v3",
    globe: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18M3 12h18M12 3c5 5 5 13 0 18M12 3c-5 5-5 13 0 18",
  };
  const SVG = "http://www.w3.org/2000/svg";
  function svg(tag, attributes, ...children) {
    const element = document.createElementNS(SVG, tag);
    for (const [name, value] of Object.entries(attributes)) element.setAttribute(name, value);
    element.append(...children);
    return element;
  }
  function Icon(name) {
    return svg("svg", { viewBox: "0 0 24 24", class: "icon", "aria-hidden": "true" }, svg("path", { d: ICONS[name] }));
  }
  function IconButton(icon, label, onclick, properties = {}) {
    return el("button", { type: "button", class: "icon-button", "aria-label": label, title: label, onclick, ...properties }, Icon(icon));
  }
  const Idea = () => el("span", { class: "idea", title: t("ideaHint") }, t("idea"), el("span", { class: "hidden" }, `: ${t("ideaHint")}`));

  const formatDate = (value) =>
    new Date(value * 1000).toLocaleDateString(state.language === "de" ? "de-DE" : "en-GB", { day: "numeric", month: "long", year: "numeric" });

  /** Show text of a document. Each mark for unreadable text gets a name. */
  function documentText(text) {
    return text.split(new RegExp(`(${UNREADABLE})`)).filter(Boolean).map((part) =>
      part === UNREADABLE
        ? el("span", { class: "unreadable", role: "img", "aria-label": t("unreadableMark"), title: t("unreadableMark") }, part)
        : part);
  }

  /** Like page_at and heading_at in the core. */
  const lastStarted = (items, offset) => items.filter((item) => item.start <= offset).at(-1);
  function describePlace(citation) {
    const file = documents[citation.match.document];
    const page = lastStarted(file.pages, citation.start);
    const heading = lastStarted(file.headings, citation.start);
    return [page && t("page", { n: page.number }), heading && t("section", { name: heading.text })].filter(Boolean).join(", ");
  }
  function describeWarning(warning) {
    return t(`warning.${warning.code}`, { n: warning.count, pages: warning.pages });
  }

  const announcer = el("div", { class: "hidden", role: "status", "aria-live": "polite" });
  const announce = (text) => { announcer.textContent = text; };
  let toastTimer;
  function toast(text) {
    const box = document.getElementById("toast");
    box.textContent = text;
    box.classList.add("shown");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(hideToast, 4000);
  }
  function hideToast() {
    const box = document.getElementById("toast");
    box.classList.remove("shown");
    box.textContent = "";
  }

  /** Files that were only dropped into a chat are not part of the library. */
  const isStored = (file) => file.stored !== false;
  /** The one place that decides which documents the open workspace can see. */
  const storedFiles = () => Object.values(documents).filter((file) => isStored(file) && file.workspace === state.workspace.id);
  const isInWorkspace = (item, workspace) => (item.workspace ?? "home") === workspace.id;
  const isHere = (item) => isInWorkspace(item, state.workspace);
  const workspaceName = (workspace) => workspace.name ?? t("workspaceNames")[workspace.id];

  /* ---------- Chat ---------- */

  function SourceCard(citation, index, citations) {
    if (!citation.match) {
      return el("li", { class: "source source-missing" },
        el("blockquote", {}, citation.text),
        el("p", { class: "note note-warning" }, Icon("warning"), t("notFound")));
    }
    const file = documents[citation.match.document];
    const [latest, ...others] = file.originals;
    const real = citations.filter((other) => other.match);
    const open = (event) => openViewer({ document: file.id, citations: real, index: real.indexOf(citation), opener: event.currentTarget });
    return el("li", { class: "source" },
      file.picture && PICTURES[file.picture](),
      el("blockquote", {}, documentText(citation.text)),
      file.picture && el("p", { class: "note" }, t("readByModel")),
      citation.text.includes(UNREADABLE) && el("p", { class: "note" }, t("quoteUnreadable")),
      citation.unclear_dash && el("p", { class: "note note-warning" }, Icon("warning"), t("unclearDash")),
      el("button", { type: "button", class: "source-link", onclick: open },
        Icon("file"),
        el("span", { class: "source-place" },
          el("strong", {}, file.filename),
          !isHere(file) && el("span", {}, `${t("workspace")}: ${workspaceName(state.workspaces.find((one) => one.id === file.workspace))}`),
          !isStored(file) && el("span", {}, t("notStored")),
          el("span", {}, describePlace(citation)),
          el("span", {}, t("lastChanged", { date: formatDate(latest.modified) }),
            others.length > 0 && `, ${t("otherPlaces", { n: others.length })}`)),
        el("span", { class: "source-open" }, t("openSource"), Icon("right"))));
  }

  function Guess(answer) {
    return el("section", { class: "guess", "aria-label": t("guessTitle") },
      el("h3", {}, Icon("question"), t("guessTitle")),
      el("p", { lang: answer.language }, answer.guess),
      el("p", { class: "note" }, t("guessNote")));
  }

  function Warnings(warnings) {
    return el("section", { class: "warnings", "aria-label": t("unreadParts") },
      el("h3", {}, Icon("warning"), t("unreadParts")),
      el("ul", {}, warnings.map((warning) =>
        el("li", {}, el("strong", {}, documents[warning.document].filename), ` ${describeWarning(warning)}`))));
  }

  function FileButton(id) {
    return el("button", { type: "button", class: "file-button", onclick: (event) => openViewer({ document: id, citations: [], index: 0, opener: event.currentTarget }) },
      Icon("file"), documents[id].filename);
  }

  /** Everything that leaves the computer, word for word. Folder names stay here, except years. */
  function SentText(question, passages, files) {
    const list = (lines) => el("ul", { class: "preview" }, lines.map((line) => el("li", {}, documentText(line))));
    return el("div", {}, el("p", {}, t("sendQuestion")), list([question]),
      el("p", {}, t("sendPassages")), list(passages), el("p", {}, t("sendFiles")), list(files));
  }

  /** Split a text into normal parts and the items of the review, such as names.
   * Each character gets an owner. Hidden items come last, so nothing that is shown can win
   * against them, and longer items win against shorter ones. */
  function findItems(text, items) {
    const owners = new Array(text.length).fill(null);
    const order = [...items].sort((a, b) => a.hidden - b.hidden || a.text.length - b.text.length);
    for (const item of order) {
      const exactText = item.text.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
      for (const match of text.matchAll(new RegExp(exactText, "giu"))) owners.fill(item, match.index, match.index + match[0].length);
    }
    const parts = [];
    for (let start = 0, end = 0; start < text.length; start = end) {
      while (end < text.length && owners[end] === owners[start]) end += 1;
      parts.push({ text: text.slice(start, end), item: owners[start] });
    }
    return parts;
  }
  /** The name of a replacement, such as "[Name 2]". The same text always gets the same one. */
  function replacement(item, items) {
    const number = items.filter((other) => other.kind === item.kind).indexOf(item) + 1;
    return `[${t("hiddenKinds")[item.kind]} ${number}]`;
  }
  const cleanText = (text, items) =>
    findItems(text, items).map((part) => (part.item?.hidden ? replacement(part.item, items) : part.text)).join("");

  /** The date and the start of a file. Only whole lines are used: half a name would not be found and hidden. */
  function fileStart(id) {
    const { filename, originals, text } = documents[id];
    return t("fileStart", { file: filename, date: formatDate(originals[0].modified), start: text.split("\n").slice(0, 2).join(" / ") });
  }

  /** These lines are written once. In another language, a date that the user hid would look different and be sent. */
  const fileLines = (review) => (review.fileLines ??= review.files.map(fileStart));

  /** Record what is sent and show the answer. The prototype sends nothing. */
  function sendReview(turn) {
    // Five minutes can end while the user is still checking. Then Zambeel asks again.
    if (!mayGoOnline()) return toast(t("permissionOver"));
    const { items, passages, covers, withPicture } = turn.review;
    turn.result = {
      ...chats.find((chat) => chat.question === turn.question),
      sentQuestion: cleanText(turn.question, items),
      sent: passages.map((text) => cleanText(text, items)),
      sentFiles: fileLines(turn.review).map((text) => cleanText(text, items)),
      sentPicture: withPicture ? covers.map((cover) => ({ ...cover })) : null,
    };
    announce(`${t("answerReady")} ${turn.result.answer.text}`);
  }
  const chatKey = () => `${state.workspace.id}/${state.view.id}`; // Every workspace has a chat "new".
  /** The permission to go online: for this chat with an end time, or always in the settings. */
  const mayGoOnline = () => state.online === "always" || (state.onlineUntil.get(chatKey()) ?? 0) > Date.now();

  /** Change the setting for going online. "Never" also ends every earlier permission. */
  function setOnline(value) {
    state.online = value;
    if (value === "never") state.onlineUntil.clear();
  }

  /** After "It's fine, don't ask again", the example is sanitized and sent without showing it first.
   * A review that is already open stays open, because the user may have changed it. */
  function sendWithoutReview() {
    if (state.view.name !== "chat" || state.sanitize !== "auto") return;
    for (const turn of state.turns[state.view.id]) {
      if (turn.review && !turn.review.cleaned && !turn.result && !turn.note && mayGoOnline()) sendReview(turn);
    }
  }
  const ReviewButton = (label, work, main) =>
    el("button", { type: "button", class: `button${main ? " button-main" : ""}`, onclick: () => { work(); redrawChat(); } }, t(label));
  const TryAgain = (turn) => el("p", {}, ReviewButton("tryAgain", () => {
    turn.review = startReview(chats.find((chat) => chat.question === turn.question).review);
    turn.result = turn.note = null;
    sendWithoutReview();
  }));

  /** One line of the review. Each item is a button that hides or shows it. */
  function ReviewLine(text, line, review) {
    if (!review.cleaned) return el("li", {}, text);
    return el("li", {}, findItems(text, review.items).map(({ text: part, item }) => {
      if (!item) return part;
      return el("button", {
        type: "button", class: `item${item.hidden ? " item-hidden" : ""}`, "aria-pressed": String(item.hidden),
        title: t(item.hidden ? "showItem" : "hideItem", { text: item.text }), "data-key": `${line}-${review.items.indexOf(item)}`,
        onclick: () => { item.hidden = !item.hidden; redrawChat(); },
      }, item.hidden ? replacement(item, review.items) : part);
    }));
  }

  /** Hide a text that Zambeel did not find. */
  function HideMore(turn) {
    const { review } = turn;
    const input = el("input", { autocomplete: "off", minlength: 2, required: true, "data-key": "hide-more",
      value: review.typed ?? "", oninput: () => { review.typed = input.value; } });
    const hide = (event) => {
      event.preventDefault();
      const item = { kind: "extra", text: input.value.trim(), hidden: true };
      if (item.text.length < 2) return;
      const isThere = [turn.question, ...review.passages, ...fileLines(review)].some((line) => findItems(line, [item]).some((part) => part.item));
      if (!isThere) { toast(t("notInText")); return; }
      const known = review.items.find((other) => other.text.toLowerCase() === item.text.toLowerCase());
      if (known) known.hidden = true;
      else review.items.push(item);
      review.typed = "";
      redrawChat();
    };
    return el("form", { class: "hide-more", onsubmit: hide },
      el("label", {}, el("span", {}, t("hideMore")), input), el("button", { class: "button" }, t("hide")));
  }

  /** Ask before going online. This comes first and is separate from sanitizing. "Never" does not ask. */
  function OnlineQuestion(turn) {
    if (state.online === "never") {
      return el("p", { class: "note" }, t("staysOffline"), " ", el("a", { href: "#/settings" }, t("openSettings")));
    }
    const allow = (minutes) => () => { state.onlineUntil.set(chatKey(), Date.now() + minutes * 60000); sendWithoutReview(); };
    return el("section", { class: "others", "aria-label": t("onlineTitle") },
      el("h3", {}, t("onlineTitle")), el("p", {}, t(state.sanitize === "auto" ? "onlineQuestionAuto" : "onlineQuestion")),
      el("div", { class: "actions" },
        ReviewButton("allowMinutes", allow(5), true),
        ReviewButton("allowChat", allow(Infinity)),
        ReviewButton("othersNo", () => { turn.note = "notSent"; announce(t("notSent")); })));
  }

  /** Show everything that would be sent. It can be sent only after cleaning and with the user's approval. */
  function SendReview(turn) {
    const { review } = turn;
    const text = [
      el("p", {}, t("sendQuestion")), el("ul", { class: "preview" }, ReviewLine(turn.question, "question", review)),
      el("p", {}, t("sendPassages")), el("ul", { class: "preview" }, review.passages.map((line, index) => ReviewLine(line, index, review))),
      el("p", {}, t("sendFiles")), el("ul", { class: "preview" }, fileLines(review).map((line, index) => ReviewLine(line, `file-${index}`, review)))];
    const cancel = ReviewButton("cancel", () => { turn.note = "notSent"; announce(t("notSent")); });
    if (!review.cleaned) {
      const sanitize = ReviewButton("sanitize", () => { review.cleaned = true; announce(t("reviewCleaned")); }, true);
      return el("section", { class: "others", "aria-label": t("reviewTitle") },
        el("h3", {}, t("reviewTitle")), el("p", { class: "note" }, t("reviewText")),
        text, el("p", {}, t("sendPicture")), CardPicture([]), el("div", { class: "actions" }, sanitize, cancel));
    }
    const { withPicture } = review;
    return el("section", { class: "others", "aria-label": t("reviewTitle") },
      el("h3", {}, t("reviewTitle")), el("p", { class: "note" }, t("reviewCleaned")),
      text, HideMore(turn), el("p", { class: "note" }, t("amountsStay")),
      el("p", {}, t("sendPicture")), withPicture ? CoverTool(review) : el("p", { class: "note" }, t("pictureOut")),
      el("p", {}, ReviewButton(withPicture ? "leavePictureOut" : "takePictureIn", () => { review.withPicture = !withPicture; })),
      el("p", { class: "note note-warning" }, Icon("warning"), t("canMiss")),
      el("div", { class: "actions" },
        ReviewButton("approveSend", () => sendReview(turn), true),
        ReviewButton("approveAlways", () => { state.sanitize = "auto"; sendReview(turn); }),
        cancel));
  }

  /** The picture of the review with its covered places. The real app must paint over the pixels
   * of a copy, so that nothing can be restored. */
  function CardPicture(covers) {
    const line = (y, text, name = "card-text") => svg("text", { x: 18, y, class: name }, text);
    return svg("svg", { viewBox: "0 0 320 190", class: "picture cover-picture", role: "group", "aria-label": t("cardPicture") },
      svg("rect", { width: 320, height: 190, class: "card-paper" }),
      line(32, "Lanternhouse Insurance", "card-title"), line(64, "Robin Beispiel"), line(90, "No. HX-0000-1234"), line(116, "12 Harbour Lane"),
      line(165, "Alarm code 0417", "card-pen"),
      ...covers.map((cover) => svg("rect", { ...cover, rx: 3, class: "cover" })));
  }

  /** Drag over the picture to cover more, click on a covered place to uncover it. */
  function CoverTool(review) {
    const picture = CardPicture(review.covers);
    picture.classList.add("can-cover");
    picture.querySelectorAll(".cover").forEach((box, index) => {
      const remove = () => { review.covers.splice(index, 1); redrawChat(); };
      for (const [name, value] of Object.entries({ tabindex: 0, role: "button", "aria-label": t("uncover"), "data-key": `cover-${index}` })) box.setAttribute(name, value);
      box.addEventListener("click", remove);
      box.addEventListener("keydown", (event) => { if (event.key === "Enter" || event.key === " ") { event.preventDefault(); remove(); } });
    });
    const place = (event) => {
      const frame = picture.getBoundingClientRect();
      const inside = (value, size) => Math.min(Math.max(value, 0), 1) * size;
      return { x: inside((event.clientX - frame.left) / frame.width, 320), y: inside((event.clientY - frame.top) / frame.height, 190) };
    };
    picture.addEventListener("pointerdown", (event) => {
      // Only the left button or the first finger draws.
      if (!event.isPrimary || event.button !== 0 || event.target.closest(".cover")) return;
      event.preventDefault();
      const first = place(event);
      const box = svg("rect", { class: "cover" });
      let area = null;
      picture.append(box);
      picture.setPointerCapture(event.pointerId);
      picture.onpointermove = (move) => {
        const last = place(move);
        area = { x: Math.min(first.x, last.x), y: Math.min(first.y, last.y), width: Math.abs(first.x - last.x), height: Math.abs(first.y - last.y) };
        for (const [name, value] of Object.entries(area)) box.setAttribute(name, value);
      };
      picture.onpointercancel = () => redrawChat(); // The system stopped the drag, so nothing is kept.
      picture.onpointerup = () => {
        if (area && area.width > 5 && area.height > 5) review.covers.push(area);
        redrawChat();
      };
    });
    return el("div", { class: "cover-tool" }, picture, el("p", { class: "note" }, t("coverHelp")));
  }

  function AnswerView(result) {
    const { answer, warnings, similar, lost_minus } = result;
    const { citations } = answer;
    const title = answer.status === "unreadable"
      ? t(citations.length > 1 ? "places" : "place")
      : t(citations.length > 1 ? "sources" : "source");
    return [
      el("p", { class: `answer-text answer-${answer.status}`, lang: answer.language }, answer.text),
      citations.some((citation) => !citation.match) && el("p", { class: "note note-warning" }, Icon("warning"), t("partUnproven")),
      lost_minus.map((number) => el("p", { class: "note note-warning" }, Icon("warning"), t("lostMinus", { number }))),
      citations.length > 0 && el("section", { "aria-label": title }, el("h3", { class: "small-title" }, title),
        el("ol", { class: "sources" }, citations.map(SourceCard))),
      answer.guess && Guess(answer),
      similar.length > 0 && el("section", { "aria-label": t("similarFiles") }, el("h3", { class: "small-title" }, t("similarFiles")),
        el("div", { class: "file-buttons" }, similar.map(FileButton))),
      warnings.length > 0 && Warnings(warnings),
      result.sent && el("p", { class: "note" }, t("restored")),
      result.sent && el("details", { class: "sent" }, el("summary", {}, t("wasSent")),
        SentText(result.sentQuestion, result.sent, result.sentFiles),
        result.sentPicture && [el("p", {}, t("sendPicture")), CardPicture(result.sentPicture)],
        el("p", { class: "note" }, t("sendNothingElse"))),
    ];
  }

  /** An answer can take a minute or more. This shows the step and the time, but never a guessed percentage. */
  function Waiting(turn) {
    turn.started ??= Date.now();
    // Invented seconds. The real app gets each step from the core. The example "Waiting" never ends and is slow.
    const stepStarts = turn.stepStarts ?? [0, 4, 50];
    const steps = t("waitingSteps").map((text) => el("li", {}, el("span", { class: "step-mark", "aria-hidden": "true" }), text));
    const time = el("span", { class: "note" });
    const patience = el("p", { class: "note" }, t("waitingLong"));
    const element = el("div", { class: "waiting" },
      el("ol", { class: "steps" }, steps),
      el("div", { class: "waiting-foot" }, el("button", { type: "button", class: "button", onclick: stop }, Icon("stop"), t("stop")), time),
      patience);
    // "setInterval" at the end of this file calls this once a second. It updates only the
    // changing parts, so the focus stays where it is.
    element.tick = () => {
      const seconds = Math.floor((Date.now() - turn.started) / 1000);
      const current = stepStarts.filter((start) => start <= seconds).length - 1;
      steps.forEach((step, index) => {
        step.className = index < current ? "done" : index === current ? "current" : "";
        if (index === current) step.setAttribute("aria-current", "step");
        else step.removeAttribute("aria-current");
      });
      time.textContent = `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
      patience.hidden = seconds < 10;
    };
    element.tick();
    return element;
  }

  function Turn(turn) {
    let content;
    if (turn.result) content = [AnswerView(turn.result), turn.review && TryAgain(turn), turn.result.answer.status === "refused" && state.workspaces.length > 1 && OtherWorkspaces(turn)];
    else if (turn.note) content = [el("p", { class: "note" }, t(turn.note)), turn.review && TryAgain(turn)];
    else if (turn.review) content = mayGoOnline() ? SendReview(turn) : OnlineQuestion(turn);
    else content = Waiting(turn);
    return el("article", { class: "turn" },
      el("div", { class: "question" }, el("h2", { class: "hidden" }, t("you")), el("p", {}, turn.question)),
      el("div", { class: "answer" }, el("span", { class: "avatar" }, Icon("bag")),
        el("div", { class: "answer-body" }, el("h2", { class: "hidden" }, t("zambeel")), content)));
  }

  function Welcome() {
    const suggestions = chats.filter((chat) => isHere(chat) && ["source", "versions", "guess", "warning", "work"].includes(chat.id));
    return el("div", { class: "welcome" },
      el("span", { class: "welcome-bag" }, Icon("bag")),
      el("h1", { tabindex: -1 }, t("welcome")),
      el("p", {}, t("welcomeText")),
      suggestions.length > 0 && el("h2", { class: "small-title" }, t("tryOne")),
      el("div", { class: "suggestions" }, suggestions.map((chat) =>
        el("button", { type: "button", onclick: () => ask(chat.question) }, chat.question))));
  }

  const isWaiting = (turns) => turns.some((turn) => !turn.result && !turn.note && !turn.review);

  /** Make the box for the question as high as its text. */
  function fitQuestion() {
    const input = document.getElementById("question");
    if (!input) return;
    input.style.height = "auto";
    input.style.height = `${Math.min(input.scrollHeight, 180)}px`;
  }

  function Composer(turns) {
    const waiting = isWaiting(turns);
    const input = el("textarea", {
      id: "question", rows: 1, placeholder: t("askPlaceholder", { name: workspaceName(state.workspace) }), value: state.drafts[state.view.id] ?? "",
      oninput: () => { state.drafts[state.view.id] = input.value; fitQuestion(); },
      onkeydown: (event) => {
        // "isComposing": Enter that only finishes a character, such as in Chinese.
        if (event.key !== "Enter" || event.shiftKey || event.isComposing) return;
        event.preventDefault();
        if (!waiting) ask(input.value);
      },
    });
    return el("form", { class: "composer", onsubmit: (event) => { event.preventDefault(); if (!waiting) ask(input.value); } },
      IconButton("plus", t("attach"), attach),
      el("label", { class: "hidden", for: "question" }, t("askLabel")),
      input,
      waiting
        ? el("button", { type: "button", class: "send", "aria-label": t("stop"), title: t("stop"), onclick: stop }, Icon("stop"))
        : el("button", { type: "submit", class: "send", "aria-label": t("send"), title: t("send") }, Icon("send")));
  }

  /** A file in this chat. Nothing is stored before the user says so. */
  function Attachment(one) {
    const { source } = one;
    const file = documents[source.document];
    const update = (work) => () => { work(); drawSidebar(); redrawChat(); };
    const button = (label, work, main) => el("button", { type: "button", class: `button${main ? " button-main" : ""}`, onclick: update(work) }, t(label));
    const store = () => { file.stored = true; file.added = Date.now() / 1000; one.decided = true; };
    const onlyChat = () => button("onlyChat", () => { one.onlyChat = true; });

    /** Return the text and the buttons for the state of this file. */
    function describe() {
      if (!one.ready) return [t("attachReading"), button("cancel", () => {
        clearTimeout(one.timer);
        state.attached[state.view.id] = state.attached[state.view.id].filter((other) => other !== one);
      })];
      if (source.kind === "unusable") return [t("attachUnusable")];
      if (source.kind === "same") {
        if (file.originals.some((original) => original.path === source.path)) return [t(one.decided ? "placeRemembered" : "attachKnown")];
        const { path } = file.originals[0];
        return [t("attachSame", { file: file.filename, folder: path.slice(0, path.lastIndexOf("/")) }), button("rememberPlace", () => {
          file.originals.push({ ...file.originals[0], path: source.path });
          one.decided = true;
        })];
      }
      if (isStored(file)) {
        if (!one.decided) return [t("attachKnown")];
        if (!one.newer) return [t("attachStored")];
        if (one.replaced) return [t("factForgotten", source)];
        return [t("attachUpdated", source), el("button", { type: "button", class: "button", onclick: () => confirmFirst({
          title: t("forgetTitle"), lines: [t("forgetText", source)], action: t("forget"),
          run: () => { one.replaced = true; redrawChat(); },
        }) }, t("forgetFact"))];
      }
      // This belongs to the chat and not to the file, so another chat asks again.
      if (one.onlyChat) return [t("attachChat"), button("storeAnyway", store, true)];
      if (source.kind === "newer") {
        // Only the user knows for sure, so this is a question and never a fact.
        const older = documents[source.older];
        return [t("attachNewer", { file: older.filename, date: formatDate(older.originals[0].modified) }), [
          button("storeNewer", () => { store(); one.newer = true; }, true), button("storeSeparate", store),
          onlyChat()]];
      }
      // Other workspaces are searched only with permission. The button is the same for every new file.
      const look = one.lookedElsewhere || state.searchOthers === "always";
      const twin = look && Object.values(documents).find((other) => other !== file && isStored(other) && !isHere(other) && other.text === file.text);
      const found = !look ? "" : twin ? t("sameElsewhere", { name: workspaceName(state.workspaces.find((one) => one.id === twin.workspace)) }) : t("notElsewhere");
      return [`${t("attachAsk")} ${found}`.trim(), [button("storeIt", store, true), onlyChat(), !look && button("lookElsewhere", () => { one.lookedElsewhere = true; })]];
    }
    const [text, buttons] = describe();
    return el("li", { class: "attachment" }, Icon(source.kind === "unusable" ? "warning" : "file"),
      el("div", { class: "attachment-text" }, el("strong", {}, source.name), el("p", { class: "note" }, text),
        !one.ready && el("div", { class: "progress", "aria-hidden": "true" }, el("i"))),
      buttons && el("div", { class: "attachment-actions" }, buttons));
  }

  /** Add the next invented file to the open chat. A real file is never read. */
  function attach() {
    const files = state.attached[state.view.id];
    const next = state.workspace.id === "home" && droppedFiles.find((source) => !files.some((one) => one.source === source));
    if (!next) return toast(t("noMoreFiles"));
    const one = { source: next, ready: false };
    one.timer = setTimeout(() => {
      one.ready = true;
      if (state.view.name === "chat" && state.attached[state.view.id].includes(one)) redrawChat();
    }, READING_TIME);
    files.push(one);
    redrawChat();
    toast(t("exampleFile"));
  }

  /** Draw the chat again without moving it. */
  function redrawChat() {
    const place = document.querySelector(".chat-scroll")?.scrollTop ?? 0;
    const hadFocus = document.activeElement === document.body || document.activeElement.closest(".chat");
    const { key } = document.activeElement.dataset; // Names a control that is drawn again.
    drawMain();
    document.querySelector(".chat-scroll").scrollTop = place;
    const same = key && document.querySelector(`.chat [data-key="${key}"]`);
    if (hadFocus) (same || document.getElementById("question")).focus({ preventScroll: true });
  }

  function ChatView() {
    const turns = state.turns[state.view.id];
    const example = chats.find((chat) => chat.id === state.view.id);
    return el("div", { class: "chat" },
      el("div", { class: "chat-scroll" },
        el("div", { class: "column" },
          turns.length === 0 ? Welcome() : [
            el("h1", { class: example ? "chat-title" : "hidden", tabindex: -1 }, example ? t(`example.${example.label}`) : t("newChat")),
            turns.map(Turn),
          ])),
      el("div", { class: "column" },
        state.attached[state.view.id].length > 0 && el("ul", { class: "attachments", "aria-label": t("attached") }, state.attached[state.view.id].map(Attachment)),
        Composer(turns)));
  }

  const simplify = (text) => text.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ").trim();

  function ask(question) {
    if (!question.trim()) return;
    const { id } = state.view;
    const { workspace } = state;
    const turn = { question: question.trim(), started: Date.now(), stepStarts: [0, 1, 3] };
    const same = chats.filter((chat) => simplify(chat.question) === simplify(question) && !chat.waiting);
    let known = same.find(isHere) ?? same[0];
    const available = (file) => isStored(documents[file]) || state.attached[id].some((one) => one.ready && one.source.document === file);
    // A document that is not here, such as one of another workspace, gives a plain "I don't know".
    if (known && !(isHere(known) && (known.attached ?? []).every(available))) known = refuse(known.answer.language);
    state.turns[id].push(turn);
    state.drafts[id] = "";
    announce(t("waiting"));
    showTurn(id);
    turn.timer = setTimeout(() => {
      if (known) turn.result = known;
      else turn.note = "prototypeOnly";
      // This also runs if the user has left the chat, so that the result is there later.
      if (known?.answer.status === "refused" && state.searchOthers === "always") searchOthers(turn, workspace, id);
      // The user may be in another workspace by now, which must not hear or show this answer.
      if (state.workspace !== workspace) return;
      announce(known ? `${t("answerReady")} ${known.answer.text}` : t("prototypeOnly"));
      showTurn(id);
    }, known ? WAITING_TIME : 600);
  }

  /** Look for an answer in the other workspaces. This runs only with permission.
   * "workspace" and "id" say to which chat the question belongs. */
  function searchOthers(turn, workspace, id) {
    turn.others = "searching";
    turn.timer = setTimeout(() => {
      turn.others = chats.find((chat) => !isInWorkspace(chat, workspace) && !chat.waiting && chat.answer.citations.length > 0
        && simplify(chat.question) === simplify(turn.question)
        && (chat.attached ?? []).every((file) => isStored(documents[file]))) ?? "none";
      if (state.workspace !== workspace || state.view.name !== "chat" || state.view.id !== id) return;
      announce(turn.others === "none" ? t("othersNone") : `${t("othersTitle")}: ${turn.others.answer.text}`);
      redrawChat();
    }, READING_TIME);
  }

  /** What follows "I don't know": a question, or what the other workspaces say. */
  function OtherWorkspaces(turn) {
    const search = () => searchOthers(turn, state.workspace, state.view.id);
    const choose = (work) => () => { work(); redrawChat(); };
    const button = (label, work, main) => el("button", { type: "button", class: `button${main ? " button-main" : ""}`, onclick: choose(work) }, t(label));
    let content;
    // The question never says if there is an answer elsewhere.
    if (!turn.others) content = [el("p", {}, t("othersAsk")), el("div", { class: "actions" },
      button("othersOnce", search, true),
      button("othersAlways", () => { state.searchOthers = "always"; search(); }),
      button("othersNo", () => { turn.others = "no"; }))];
    else if (turn.others === "no") return null;
    else if (turn.others === "searching") content = [el("p", {}, t("othersSearching")), el("div", { class: "actions" },
      button("stop", () => { clearTimeout(turn.timer); turn.others = undefined; }))];
    else if (turn.others === "none") content = el("p", {}, t("othersNone"));
    else content = [el("h3", {}, t("othersTitle")), AnswerView(turn.others)];
    return el("section", { class: "others", "aria-label": t("othersTitle") }, content);
  }

  function stop() {
    const { id } = state.view;
    for (const turn of state.turns[id].filter((one) => !one.result && !one.note && !one.review)) {
      clearTimeout(turn.timer);
      turn.note = "stopped";
    }
    announce(t("stopped"));
    showTurn(id);
  }

  /** Draw the chat again, if it is still open, and go to its last question. */
  function showTurn(id) {
    if (state.view.name !== "chat" || state.view.id !== id) return;
    const active = document.activeElement;
    const hadFocus = active === document.body || active.closest(".chat");
    drawMain();
    document.querySelector(".turn:last-of-type")?.scrollIntoView({ block: "start" });
    if (hadFocus) document.getElementById("question").focus({ preventScroll: true });
  }

  /* ---------- Source viewer ---------- */

  /** Show the stored text with its pages and headings, and mark the quote. */
  function Paper(file, citation) {
    // Offsets count whole characters, but JavaScript counts an emoji as two.
    const characters = Array.from(file.text);
    const slice = (start, end) => documentText(characters.slice(start, end).join(""));
    const headings = new Set(file.headings.map((heading) => heading.start));
    const pages = new Map(file.pages.map((page) => [page.start, page.number]));
    const paper = el("div", { class: "paper" });
    let start = 0;
    while (start < characters.length) {
      let end = characters.indexOf("\n", start);
      if (end < 0) end = characters.length;
      if (pages.has(start)) paper.append(el("p", { class: "page-number" }, t("page", { n: pages.get(start) })));
      const from = citation ? Math.min(Math.max(citation.start, start), end) : end;
      const to = citation ? Math.min(Math.max(citation.end, from), end) : end;
      paper.append(el(headings.has(start) ? "h3" : "p", {},
        slice(start, from), to > from && el("mark", { tabindex: -1 }, slice(from, to)), slice(to, end)));
      start = end + 1;
    }
    return paper;
  }

  function Viewer() {
    const { document: id, citations, index } = state.viewer;
    const citation = citations[index];
    const file = documents[citation ? citation.match.document : id];
    const go = (step) => () => { state.viewer.index += step; drawViewer(); };
    return [
      el("header", { class: "viewer-head" },
        el("h2", { id: "viewer-title", tabindex: -1 }, file.filename),
        IconButton("close", t("close"), closeViewer)),
      citations.length > 1 && el("div", { class: "quote-steps" },
        IconButton("left", t("previous"), go(-1), { disabled: index === 0 }),
        el("span", {}, t("quoteOf", { n: index + 1, total: citations.length })),
        IconButton("right", t("next"), go(1), { disabled: index === citations.length - 1 })),
      el("div", { class: "viewer-scroll", tabindex: 0, role: "group", "aria-label": t("viewer") },
        file.picture && PICTURES[file.picture](),
        file.picture && el("p", { class: "note" }, t("readByModel")),
        Paper(file, citation),
        file.warnings.length > 0 && Warnings(file.warnings.map((warning) => ({ document: file.id, ...warning }))),
        el("div", { class: "viewer-about" },
          el("p", {}, t("storedText")),
          el("h3", { class: "small-title" }, t("foundIn")),
          el("ul", {}, file.originals.map((original) =>
            el("li", {}, el("span", { class: "path" }, original.path), el("span", {}, t("lastChanged", { date: formatDate(original.modified) }))))),
          el("p", {}, el("button", { type: "button", class: "button", onclick: () => toast(t("notInPrototype")) }, t("openOriginal")), " ", Idea()))),
    ];
  }

  function openViewer(viewer) {
    state.viewer = viewer;
    drawViewer();
  }

  function closeViewer() {
    const opener = state.viewer?.opener;
    state.viewer = null;
    drawViewer();
    if (opener?.isConnected) opener.focus();
    else document.querySelector("main h1")?.focus();
  }

  function drawViewer() {
    const dialog = document.getElementById("viewer");
    dialog.close();
    dialog.replaceChildren();
    if (!state.viewer) return;
    dialog.append(...Viewer().filter(Boolean));
    // Beside the chat if there is room, otherwise on top of it.
    if (narrow.matches) dialog.showModal();
    else dialog.show();
    document.getElementById("viewer-title").focus({ preventScroll: true });
    dialog.querySelector("mark")?.scrollIntoView({ block: "center" });
  }

  /* ---------- Library ---------- */

  function DetailsForm(file) {
    const field = (label, control) => el("label", {}, el("span", {}, label), control);
    const form = el("form", { class: "details-form", onsubmit: (event) => {
      event.preventDefault();
      file.kind = form.elements.kind.value;
      file.details = file.details.map(([name]) => [name, form.elements[name].value]);
      drawMain();
      document.querySelector(`.library [data-document="${file.id}"] summary`).focus();
      toast(t("saved"));
    } },
      el("p", { class: "note" }, t("detailsText")),
      field(t("kindLabel"), el("select", { name: "kind" }, Object.entries(t("kind")).map(([value, name]) =>
        el("option", { value, selected: value === file.kind }, name)))),
      file.details.map(([name, value]) => field(t(`field.${name}`), el("input", { name, value, autocomplete: "off" }))),
      el("button", { class: "button" }, t("save")));
    return form;
  }

  function LibraryItem(file) {
    return el("li", { class: "library-item", "data-document": file.id },
      el("div", { class: "library-row" },
        el("span", { class: "file-badge" }, Icon("file")),
        el("div", { class: "library-name" },
          el("h2", {}, file.filename),
          el("p", { class: "note" }, `${t(`kind.${file.kind}`)}, ${t("lastChanged", { date: formatDate(file.originals[0].modified) })}`),
          file.warnings.length > 0 && el("p", { class: "note note-warning" }, Icon("warning"), t("hasWarnings"))),
        el("button", { type: "button", class: "button", "aria-label": `${t("open")}: ${file.filename}`,
          onclick: (event) => openViewer({ document: file.id, citations: [], index: 0, opener: event.currentTarget }) }, t("open"))),
      el("details", {}, el("summary", {}, t("details")), DetailsForm(file)));
  }

  function LibraryView() {
    const list = el("ul", { class: "library" });
    const count = el("p", { class: "note", role: "status" });
    const fill = () => {
      const found = storedFiles().filter((file) => simplify(file.filename).includes(simplify(state.search)));
      list.replaceChildren(...found.map(LibraryItem));
      count.textContent = found.length ? t("count", { n: found.length }) : t(storedFiles().length ? "noFiles" : "noDocuments");
    };
    fill();
    return Page(t("library"), t("libraryText"), [
      el("div", { class: "toolbar" },
        el("input", { type: "search", "aria-label": t("search"), placeholder: t("search"), value: state.search,
          oninput: (event) => { state.search = event.target.value; fill(); } }),
        el("button", { type: "button", class: "button button-main", onclick: () => toast(t("notInPrototype")) }, Icon("plus"), t("addFiles"))),
      count, list,
    ]);
  }

  /* ---------- Pictures ---------- */

  function GardenPicture() {
    const label = (x, y, text) => svg("text", { x, y, class: "picture-label" }, text);
    return svg("svg", { viewBox: "0 0 200 130", class: "picture", role: "img", "aria-label": t("gardenPicture") },
      svg("rect", { width: 200, height: 130, class: "picture-sky" }),
      svg("path", { d: "M90 112H16V16h168v96h-54", class: "picture-bike" }),
      svg("rect", { x: 128, y: 28, width: 42, height: 28, class: "picture-person" }),
      svg("circle", { cx: 66, cy: 94, r: 6, class: "picture-person" }),
      label(149, 70, "Shed"), label(66, 82, "Tap"), label(110, 116, "Gate"));
  }
  const PICTURES = { garden: GardenPicture };

  /* ---------- Inbox ---------- */

  function PersonPicture() {
    return svg("svg", { viewBox: "0 0 200 130", class: "picture", role: "img", "aria-label": t("personPicture") },
      svg("rect", { width: 200, height: 130, class: "picture-sky" }),
      svg("rect", { y: 100, width: 200, height: 30, class: "picture-ground" }),
      svg("circle", { cx: 62, cy: 38, r: 11, class: "picture-person" }),
      svg("path", { d: "M50 104V68a12 12 0 0 1 24 0v36z", class: "picture-person" }),
      svg("path", { d: "M104 92a14 14 0 1 0 .1 0M156 92a14 14 0 1 0 .1 0M104 106l16-28h26l10 28M120 78l14 28 12-28M116 70h10M146 78l-3-12h9", class: "picture-bike" }));
  }

  /* A workspace that only reads its folders has nothing to sort. */
  const sorts = () => state.workspace.mode === "import";
  const questions = () => state.inbox.filter((item) => isHere(item) && (sorts() || item.type === "unreadable"));
  const suggestions = () => state.newFiles.filter((item) => isHere(item) && item.target && sorts());
  const nameOf = (item) => (item.document ? documents[item.document].filename : item.file);

  /** Draw the inbox again and stay at the same place. */
  function redrawInbox() {
    const place = document.querySelector(".page").scrollTop;
    drawSidebar();
    drawMain();
    document.querySelector(".page").scrollTop = place;
    document.querySelector("main h1").focus({ preventScroll: true });
  }
  function finishItem(item, message) {
    state.inbox = state.inbox.filter((other) => other !== item);
    toast(message);
    redrawInbox();
  }
  /** The folder that Zambeel would choose, or nothing if it cannot tell. */
  const autoFolder = (item) => (item.autoKind ? t(`kind.${item.autoKind}`) : item.auto);

  /** Let Zambeel decide. What it cannot decide stays in the queue. */
  function decideAlone(items) {
    const before = state.sorted.length;
    for (const item of items) {
      if (!autoFolder(item)) { item.tried = true; continue; }
      state.inbox = state.inbox.filter((other) => other !== item);
      state.sorted.push({ item, folder: autoFolder(item) });
    }
    const sorted = state.sorted.slice(before);
    const left = questions().filter((item) => item.tried).length;
    const done = sorted.length === 1
      ? t("sortedInto", { file: nameOf(sorted[0].item), folder: sorted[0].folder })
      : sorted.length > 1 && t("sortedCount", { n: sorted.length });
    toast([done, left > 0 && t("needsYou", { n: left })].filter(Boolean).join(" "));
    redrawInbox();
  }

  function InboxItem(item) {
    // Typed answers are kept in the item, because the page is drawn again after each decision.
    const answer = el("input", { required: true, autocomplete: "off", value: item.answer ?? "", oninput: () => { item.answer = answer.value; } });
    const into = (folder) => () => finishItem(item, t("sortedInto", { file: nameOf(item), folder }));
    const button = (text, onclick) => el("button", { type: "button", class: "button", onclick }, text);
    const skip = (folder) => () => finishItem(item, `${t("sortedInto", { file: nameOf(item), folder })}. ${t("stillSearchable")}`);
    const save = () => el("button", { class: "button button-main" }, t("save"));
    const decide = !item.tried && button(t("decide"), () => decideAlone([item]));
    const kinds = { person: "personTitle", unreadable: "unreadableTitle", kind: "kindTitle", mismatch: "mismatchTitle" };
    const parts = {
      person: () => [
        PersonPicture(), el("p", {}, t("personText")), el("label", {}, el("span", {}, t("fileName")), answer),
        el("div", { class: "actions" }, save(), decide, button(t("skip"), skip(item.skip ?? t("unsorted"))))],
      unreadable: () => [
        el("p", {}, el("strong", {}, t("placesCount", { n: item.places }))),
        item.quote ? [
          el("blockquote", {}, documentText(item.quote.text)),
          el("p", {}, t("unreadableText")),
          el("p", {}, el("button", { type: "button", class: "file-button", onclick: (event) =>
            openViewer({ document: item.document, citations: [item.quote], index: 0, opener: event.currentTarget }) }, Icon("file"), t("openSource"))),
          el("label", {}, el("span", {}, t("missingText")), answer)] : el("p", {}, t("manyPlaces")),
        el("div", { class: "actions" }, item.quote && save(), decide, button(t("skipDocument"), () => finishItem(item, t("skippedPlaces"))))],
      kind: () => [
        el("fieldset", {}, el("legend", {}, t("kindText")),
          el("div", { class: "chips" }, item.choices.map((kind) =>
            el("label", {}, el("input", { type: "radio", name: `kind-${item.id}`, value: kind, checked: kind === (item.choice ?? item.choices[0]), onchange: () => { item.choice = kind; } }), el("span", {}, t(`kind.${kind}`)))))),
        el("div", { class: "actions" }, save(), decide, button(t("skip"), skip(item.skip ?? t("unsorted"))))],
      mismatch: () => [
        el("p", {}, t("mismatchText", { current: item.current, better: item.auto })),
        el("div", { class: "actions" }, button(t("useFolder", { name: item.auto }), into(item.auto)), button(t("keepFolder", { name: item.current }), into(item.current)))],
    };
    const done = (event) => {
      event.preventDefault();
      if (answer.isConnected && !answer.value.trim()) { // Only spaces are no answer.
        answer.value = "";
        answer.reportValidity();
        return;
      }
      const kind = event.target.elements[`kind-${item.id}`]?.value;
      if (item.type === "person") finishItem(item, t("storedAs", { name: answer.value.trim(), folder: item.skip ?? item.auto }));
      else if (kind) into(t(`kind.${kind}`))();
      else finishItem(item, t("saved"));
    };
    return el("li", { class: "card" }, el("form", { onsubmit: done },
      el("h3", {}, t(kinds[item.type])),
      el("p", { class: "note" }, nameOf(item)),
      item.tried && el("p", { class: "note note-warning" }, Icon("warning"), t("tried")),
      parts[item.type]()));
  }

  /** A file that was dropped into the inbox. It is only moved after a click. */
  function NewFile(item) {
    const decide = (message) => () => {
      state.newFiles = state.newFiles.filter((other) => other !== item);
      toast(t(message));
      drawSidebar();
      drawMain();
      document.querySelector("main h1").focus();
    };
    return el("li", { class: "card new-file" },
      el("h3", {}, Icon("file"), item.file),
      el("p", { class: "note" }, item.target ? (sorts() ? t("suggestFolder", { name: item.target }) : t("attachStored")) : t("reading")),
      item.target && sorts() && el("div", { class: "actions" },
        el("button", { type: "button", class: "button button-main", onclick: decide("moved") }, t("moveThere")),
        el("button", { type: "button", class: "button", onclick: decide("left") }, t("leaveHere"))));
  }

  function InboxView() {
    const open = questions();
    const count = (...types) => open.filter((item) => types.includes(item.type)).length;
    const undecided = open.filter((item) => !item.tried);
    const sorted = state.sorted.filter(({ item }) => isHere(item));
    const files = state.newFiles.filter(isHere);
    return Page(t("inbox"), t("inboxText"), [
      el("h2", { class: "part-title" }, t("newFiles")),
      el("div", { class: "drop" }, Icon("tray"), el("strong", {}, t("dropTitle")), el("p", { class: "note" }, t("dropText")),
        el("button", { type: "button", class: "button", onclick: () => toast(t("notInPrototype")) }, Icon("plus"), t("chooseFiles"))),
      el("ul", { class: "cards" }, files.map(NewFile)),
      sorts() && sorted.length > 0 && [
        el("h2", { class: "part-title" }, t("sortedByZambeel")),
        el("ul", { class: "card sorted" }, sorted.map((entry) => el("li", {},
          el("span", {}, t("sortedInto", { file: nameOf(entry.item), folder: entry.folder })),
          el("button", { type: "button", class: "button", "aria-label": `${t("undo")}: ${nameOf(entry.item)}`, onclick: () => {
            state.sorted = state.sorted.filter((other) => other !== entry);
            state.inbox.push(entry.item);
            redrawInbox();
          } }, t("undo")))))],
      el("h2", { class: "part-title" }, t("questions")),
      open.length === 0
        ? el("div", { class: "empty" }, Icon("tray"), el("h3", {}, t("inboxEmpty")), el("p", {}, t("inboxEmptyText")))
        : [
          el("div", { class: "card queue" },
            el("p", {}, el("strong", {}, t("queue", { n: open.length }))),
            el("p", { class: "note" }, t("queueParts", { pictures: count("person"), unreadable: count("unreadable"), sort: count("kind", "mismatch") })),
            undecided.length > 0 && el("div", { class: "actions" },
              el("button", { type: "button", class: "button button-main", onclick: () => decideAlone(undecided) }, t("decideAll")))),
          el("ul", { class: "cards" }, open.map(InboxItem)),
          el("button", { type: "button", class: "button", onclick: () => confirmFirst({
            title: t("clearTitle"), lines: [t("clearText")], action: t("clearInbox"),
            run: () => { state.inbox = state.inbox.filter((item) => !open.includes(item)); toast(t("cleared")); redrawInbox(); },
          }) }, t("clearInbox"))],
    ]);
  }

  /* ---------- Settings ---------- */

  /** A list of choices. Each one is [value, title, text, isIdea]. */
  function Choices(name, label, choices, selected, onchoose) {
    return el("fieldset", { class: "choices" }, el("legend", { class: "hidden" }, label),
      choices.map(([value, title, text, isIdea]) => el("label", { class: "choice" },
        el("input", { type: "radio", name, value, checked: value === selected, onchange: () => onchoose(value) }),
        el("span", {}, el("strong", {}, title, " ", isIdea && Idea()), text && el("span", { class: "note" }, text)))));
  }

  const Section = (title, text, ...children) => el("section", { class: "card" }, el("h2", {}, title), text && el("p", { class: "note" }, text), children);

  const ModeChoices = (name, selected, onchoose) =>
    Choices(name, t("modeTitle"), Object.entries(t("mode")).map(([value, [title, text]]) => [value, title, text]), selected, onchoose);

  function redrawWithFocus(name) {
    drawAll();
    document.querySelector(`input[name="${name}"]:checked`)?.focus();
  }
  function setTheme(theme) {
    state.theme = theme;
    memory.set("theme", theme);
    applyTheme();
  }
  function chooseModel(value) {
    if (value === state.model) return;
    confirmFirst({
      title: t("modelChange"),
      lines: value === "small" ? [t("modelPros"), t("modelCons"), t("modelKeeps")] : [t("models")[value], t("modelKeeps")],
      action: t("change"),
      run: () => { state.model = value; redrawWithFocus("model"); },
      cancel: () => redrawWithFocus("model"),
    });
  }

  /** Show what copying would do. Nothing is copied before the user agrees. */
  const previewCopy = (run, cancel) => confirmFirst({
    title: t("previewTitle"),
    lines: [t("previewText"), el("ul", { class: "preview" }, t("previewFolders").map((line) => el("li", {}, line))), t("previewOriginals")],
    action: t("copyNow"), run, cancel,
  });
  function chooseMode(mode) {
    const change = () => { state.workspace.mode = mode; redrawWithFocus("mode"); };
    if (mode === "import") previewCopy(change, () => redrawWithFocus("mode"));
    else change();
  }

  function SettingsView() {
    const themes = Object.entries(t("themes")).map(([value, title]) => [value, title]);
    const languages = Object.entries(TEXTS).map(([value, texts]) => [value, texts.languageName]);
    const online = Object.entries(t("onlineChoices")).map(([value, [title, text]]) => [value, title, text]);
    return Page(t("settings"), "", [
      Section(t("online"), t("onlineText"), Choices("online", t("online"), online, state.online, (value) => { setOnline(value); redrawWithFocus("online"); }),
        el("p", { class: "note" }, t("sendingNote")),
        el("p", {}, el("button", { type: "button", class: "button", onclick: () => { location.hash = "#/chat/sanitize"; } }, t("showSending")))),
      Section(t("sanitizeTitle"), t("sanitizeText"), Choices("sanitize", t("sanitizeTitle"),
        Object.entries(t("sanitizeChoices")).map(([value, [title, text]]) => [value, title, text]), state.sanitize, (value) => { state.sanitize = value; })),
      Section(t("othersTitle"), t("othersText"), Choices("others", t("othersTitle"),
        Object.entries(t("othersChoices")).map(([value, [title, text]]) => [value, title, text]), state.searchOthers, (value) => { state.searchOthers = value; })),
      Section(t("model"), t("modelText"),
        Choices("model", t("model"), [
          ["qwen3.5:9b", "qwen3.5:9b", t("models")["qwen3.5:9b"]],
          ["small", t("smallModel"), t("models").small, true]], state.model, chooseModel),
        el("p", { class: "note" }, el("strong", {}, `${t("searchModel")}: `), t("searchModelText"))),
      Section(`${t("folders")}: ${workspaceName(state.workspace)}`, "",
        el("ul", { class: "folders" }, state.workspace.folders.map((folder) => el("li", {}, el("span", { class: "path" }, folder),
          el("button", { type: "button", class: "button", "aria-label": t("removeFolder", { name: folder }), onclick: () => {
            state.workspace.folders = state.workspace.folders.filter((other) => other !== folder);
            drawSidebar();
            drawMain();
            document.getElementById("add-folder").focus();
          } }, t("remove"))))),
        el("p", {}, el("button", { type: "button", id: "add-folder", class: "button", onclick: () => toast(t("notInPrototype")) }, Icon("plus"), t("addFolder"))),
        el("h3", { class: "small-title" }, t("modeTitle")), ModeChoices("mode", state.workspace.mode, chooseMode),
        state.workspace.mode === "import" && el("p", { class: "note" }, t("deleteOriginals"))),
      Section(t("look"), "",
        el("h3", { class: "small-title" }, t("palette")),
        Choices("palette", t("palette"), Object.entries(t("palettes")), state.palette, (value) => {
          state.palette = value;
          memory.set("palette", value);
          applyTheme();
        }),
        el("h3", { class: "small-title" }, t("theme")),
        Choices("theme", t("theme"), themes, state.theme, (value) => { setTheme(value); redrawWithFocus("theme"); }),
        el("h3", { class: "small-title" }, t("uiLanguage")), el("p", { class: "note" }, t("uiLanguageText")),
        Choices("language", t("uiLanguage"), languages, state.language, (value) => { setLanguage(value); redrawWithFocus("language"); })),
      Section(t("shortcuts"), "", el("dl", { class: "shortcuts" }, t("shortcutList").map(([keys, text]) =>
        el("div", {}, el("dt", {}, el("kbd", {}, keys)), el("dd", {}, text))))),
    ]);
  }

  /** Ask before something that is hard to undo or needs an explanation. */
  function confirmFirst({ title, lines, action, run, cancel }) {
    let confirmed = false;
    const opener = document.activeElement;
    const dialog = el("dialog", { class: "confirm", "aria-labelledby": "confirm-title", onclose: () => {
      dialog.remove();
      if (confirmed) run();
      else if (cancel) cancel();
      else opener?.focus();
    } },
      el("h2", { id: "confirm-title" }, title), lines.map((line) => (typeof line === "string" ? el("p", {}, line) : line)),
      el("div", { class: "actions" },
        el("button", { type: "button", class: "button button-main", onclick: () => { confirmed = true; dialog.close(); } }, action),
        el("button", { type: "button", class: "button", autofocus: true, onclick: () => dialog.close() }, t("cancel"))));
    document.body.append(dialog);
    dialog.showModal();
  }

  /* ---------- First setup ---------- */

  function SetupView() {
    const { setup } = state;
    const error = el("p", { class: "note note-warning", role: "alert" });
    const go = (step) => () => {
      if (setup.step === 1 && step > 0 && setup.places.size === 0) {
        error.replaceChildren(Icon("warning"), t("setupNone"));
        return;
      }
      const move = () => {
        setup.step += step;
        drawAll();
        document.querySelector(".setup h1").focus();
      };
      if (setup.step === 2 && step > 0 && setup.mode === "import") previewCopy(move);
      else move();
    };
    const steps = [
      () => [
        el("h1", { tabindex: -1 }, t("setupHello")), el("p", {}, t("setupHelloText")),
        Choices("language", t("uiLanguage"), Object.entries(TEXTS).map(([value, texts]) => [value, texts.languageName]), state.language,
          (value) => { setLanguage(value); redrawWithFocus("language"); })],
      () => [
        el("h1", { tabindex: -1 }, t("setupFolders")), el("p", {}, t("setupFoldersText")),
        el("fieldset", { class: "choices" }, el("legend", { class: "hidden" }, t("setupFolders")),
          Object.entries(t("setupPlaces")).map(([value, [title, text]]) => el("label", { class: "choice" },
            el("input", { type: "checkbox", value, checked: setup.places.has(value), onchange: (event) => {
              if (event.target.checked) setup.places.add(value);
              else setup.places.delete(value);
              error.replaceChildren();
            } }),
            el("span", {}, el("strong", {}, title), el("span", { class: "note" }, text))))),
        error, el("p", { class: "note" }, t("setupReadOnly"))],
      () => [
        el("h1", { tabindex: -1 }, t("modeTitle")),
        ModeChoices("setup-mode", setup.mode, (value) => { setup.mode = value; })],
      () => [
        el("h1", { tabindex: -1 }, t("setupOnline")), el("p", {}, t("setupOnlineText")),
        Choices("setup-online", t("setupOnline"), [["never", ...t("setupLocal")], ["ask", ...t("setupAsk")]], setup.online, (value) => { setup.online = value; })],
      () => [el("h1", { tabindex: -1 }, t("setupDone")), el("p", {}, t("setupDoneText"))],
    ];
    const last = setup.step === steps.length - 1;
    const finish = () => { enterWorkspace("home"); setOnline(setup.online); state.workspace.mode = setup.mode; setup.step = 0; location.hash = "#/chat/new"; };
    return el("div", { class: "setup" }, el("div", { class: "setup-card" },
      el("span", { class: "welcome-bag" }, Icon("bag")),
      el("p", { class: "note" }, t("setupStep", { n: setup.step + 1, total: steps.length })),
      steps[setup.step](),
      el("div", { class: "actions" },
        el("button", { type: "button", class: "button button-main", onclick: last ? finish : go(1) }, t(last ? "start" : "continue")),
        setup.step > 0 && el("button", { type: "button", class: "button", onclick: go(-1) }, t("back")))));
  }

  /* ---------- Frame: sidebar, top bar and pages ---------- */

  const Page = (title, text, ...children) => el("div", { class: "page" }, el("div", { class: "column" },
    el("h1", { tabindex: -1 }, title), text && el("p", { class: "page-text" }, text), children));

  function NavLink(hash, icon, label, extra) {
    const current = hash === currentHash();
    return el("a", { href: hash, class: "nav-link", "aria-current": current && "page", onclick: () => drawer.matches && setMenu(false) }, icon && Icon(icon), el("span", {}, label), extra);
  }
  const currentHash = () => (state.view.name === "chat" ? `#/chat/${state.view.id}` : `#/${state.view.name}`);

  const SidebarFile = (file) => el("button", { type: "button", class: "nav-link", title: file.filename, onclick: (event) => {
    const opener = event.currentTarget;
    if (drawer.matches) setMenu(false);
    openViewer({ document: file.id, citations: [], index: 0, opener });
  } }, Icon("file"), el("span", {}, file.filename));

  /** The folders of the workspace, as they are on the disk. Closed until the user wants to browse. */
  function FolderTree() {
    const folderOf = (file) => {
      const { path } = file.originals[0];
      const root = state.workspace.folders.find((folder) => path.startsWith(`${folder}/`));
      // The knowledge stays if a folder is removed. Then only the name of its last folder is shown.
      if (!root) return path.split("/").slice(-2, -1);
      return path.slice(root.length + 1).split("/").slice(0, -1);
    };
    const tree = { folders: new Map(), files: [] };
    for (const file of storedFiles()) {
      let place = tree;
      for (const name of folderOf(file)) {
        if (!place.folders.has(name)) place.folders.set(name, { folders: new Map(), files: [] });
        place = place.folders.get(name);
      }
      place.files.push(file);
    }
    const Folder = (name, label, content) => {
      const key = `${state.workspace.id}:${name}`;
      return el("details", { class: "tree", open: state.openFolders.has(key),
        ontoggle: (event) => {
          if (event.target.open) state.openFolders.add(key);
          else state.openFolders.delete(key);
        } },
        el("summary", { class: "nav-link" }, Icon("folder"), el("span", {}, label)),
        [...content.folders].sort(([a], [b]) => a.localeCompare(b)).map(([child, inside]) => Folder(`${name}/${child}`, child, inside)),
        content.files.map(SidebarFile));
    };
    return Folder("", t("browse"), tree);
  }

  function Sidebar() {
    const open = questions().length + suggestions().length;
    const examples = chats.filter(isHere);
    const age = (file) => file.added ?? file.originals[0].modified;
    const recent = storedFiles().sort((a, b) => age(b) - age(a)).slice(0, 4);
    return [
      el("div", { class: "brand" }, Icon("bag"), el("span", {}, "Zambeel"),
        IconButton("close", t("closeMenu"), () => setMenu(false), { class: "icon-button menu-close" })),
      el("label", { class: "workspace-choice" }, el("span", {}, t("workspace")),
        el("select", { onchange: (event) => {
          if (event.target.value === "+") return askForWorkspace();
          openWorkspace(event.target.value);
          // With the arrow keys, the user may want the next one.
          if (!drawer.matches) document.querySelector(".workspace-choice select").focus();
        } },
          state.workspaces.map((one) => el("option", { value: one.id, selected: one === state.workspace }, workspaceName(one))),
          el("option", { value: "+" }, t("newWorkspace")))),
      el("a", { href: "#/chat/new", class: "button button-main new-chat", onclick: newChat }, Icon("plus"), t("newChat")),
      el("div", { class: "sidebar-scroll" },
        el("h2", { class: "small-title" }, t("documents")),
        recent.length > 0 ? recent.map(SidebarFile) : el("p", { class: "note tree-empty" }, t("noDocuments")),
        NavLink("#/library", "book", t("library")),
        NavLink("#/inbox", "tray", t("inbox"), open > 0 && el("span", { class: "badge" }, open)),
        FolderTree(),
        examples.length > 0 && el("h2", { class: "small-title" }, t("examples")),
        examples.map((chat) => NavLink(`#/chat/${chat.id}`, null, t(`example.${chat.label}`))),
        NavLink("#/setup", null, t("showSetup"))),
      el("div", { class: "sidebar-foot" }, NavLink("#/settings", "gear", t("settings"))),
    ];
  }

  function TopBar() {
    const dark = document.documentElement.dataset.theme === "dark";
    const status = { never: ["lock", "onlineOff"], ask: ["globe", "onlineAsk"], always: ["globe", "onlineOn"] }[state.online];
    const theme = t(`themes.${dark ? "light" : "dark"}`);
    return [
      IconButton("menu", t("menu"), () => setMenu(true), { class: "icon-button menu-open", "aria-expanded": String(state.menuOpen), "aria-controls": "sidebar" }),
      el("span", { class: "prototype" }, t("prototype")),
      el("a", { class: "status", href: "#/settings" }, Icon(status[0]), t(status[1])),
      IconButton(dark ? "sun" : "moon", `${t("theme")}: ${theme}`, () => {
        setTheme(dark ? "light" : "dark");
        drawTheme();
        document.querySelector(".top-bar > :last-child").focus();
      }),
    ];
  }

  function newChat() {
    for (const turn of state.turns.new) clearTimeout(turn.timer);
    state.turns.new = [];
    state.drafts.new = "";
    state.viewer = null;
    drawViewer();
    // The old chat ends here, so files that were not stored are forgotten.
    const forgotten = state.attached.new.map((one) => documents[one.source.document]).filter((file) => file && !isStored(file));
    state.attached.new = [];
    state.onlineUntil.delete(`${state.workspace.id}/new`);
    if (forgotten.length > 0) toast(t("forgotten"));
    // The address may already be the right one, and then nothing else would redraw.
    if (currentHash() === "#/chat/new") {
      setMenu(false);
      drawMain();
      document.getElementById("question").focus();
    }
  }

  /** Change the workspace. Each one keeps its own open question. */
  function enterWorkspace(id) {
    const next = state.workspaces.find((one) => one.id === id);
    if (next === state.workspace) return;
    state.chatsOfOthers[state.workspace.id] = { turns: state.turns.new, attached: state.attached.new, draft: state.drafts.new };
    const kept = state.chatsOfOthers[id] ?? { turns: [], attached: [], draft: "" };
    state.turns.new = kept.turns;
    state.attached.new = kept.attached;
    state.drafts.new = kept.draft;
    state.search = "";
    state.workspace = next;
    announce("");
    hideToast();
  }
  function openWorkspace(id) {
    enterWorkspace(id);
    history.pushState(null, "", "#/chat/new");
    state.view = { name: "chat", id: "new" };
    state.viewer = null;
    drawViewer();
    setMenu(false);
    drawAll();
    document.getElementById("question").focus();
  }

  function askForWorkspace() {
    let mode = "link";
    let created = null;
    const name = el("input", { required: true, maxlength: 40, autocomplete: "off", autofocus: true });
    const dialog = el("dialog", { class: "confirm", "aria-labelledby": "workspace-title", onclose: () => {
      dialog.remove();
      if (created) openWorkspace(created);
      else { drawSidebar(); document.querySelector(".workspace-choice select").focus(); }
    } },
      el("form", { onsubmit: (event) => {
        event.preventDefault();
        if (!name.value.trim()) return;
        created = `own-${state.workspaces.length}`;
        state.workspaces.push({ id: created, name: name.value.trim(), mode, folders: [] });
        dialog.close();
      } },
        el("h2", { id: "workspace-title" }, t("newWorkspace")), el("p", { class: "note" }, t("newWorkspaceText")),
        el("p", {}, el("label", {}, el("span", {}, t("workspaceName")), name)),
        el("h3", { class: "small-title" }, t("modeTitle")), ModeChoices("new-mode", mode, (value) => { mode = value; }),
        el("div", { class: "actions" }, el("button", { class: "button button-main" }, t("create")),
          el("button", { type: "button", class: "button", onclick: () => dialog.close() }, t("cancel")))));
    document.body.append(dialog);
    dialog.showModal();
  }

  function setMenu(open) {
    const changed = state.menuOpen !== open;
    state.menuOpen = open;
    const covered = open && drawer.matches;
    document.getElementById("sidebar").classList.toggle("open", open);
    document.getElementById("scrim").hidden = !covered;
    document.getElementById("content").inert = covered;
    document.querySelector(".menu-open")?.setAttribute("aria-expanded", String(open));
    if (changed && drawer.matches) document.querySelector(open ? ".menu-close" : ".menu-open")?.focus();
  }

  const VIEWS = { chat: ChatView, library: LibraryView, inbox: InboxView, settings: SettingsView, setup: SetupView };
  const put = (id, children) => document.getElementById(id).replaceChildren(...[children].flat().filter(Boolean));
  const drawSidebar = () => {
    const place = document.querySelector(".sidebar-scroll")?.scrollTop ?? 0;
    put("sidebar", Sidebar());
    document.querySelector(".sidebar-scroll").scrollTop = place;
  };
  const drawMain = () => {
    put("main", VIEWS[state.view.name]());
    fitQuestion();
    document.getElementById("app").classList.toggle("in-setup", state.view.name === "setup");
    document.title = `${state.view.name === "chat" ? "" : `${t(state.view.name === "setup" ? "setupHello" : state.view.name)} - `}Zambeel`;
  };
  function drawAll() {
    const place = document.querySelector(".page")?.scrollTop ?? 0;
    document.querySelector(".skip").textContent = t("skipToContent");
    document.getElementById("sidebar").setAttribute("aria-label", t("navigation"));
    put("top-bar", TopBar());
    drawSidebar();
    drawMain();
    if (state.viewer) drawViewer();
    const page = document.querySelector(".page");
    if (page) page.scrollTop = place;
  }

  /** The colours come from styles.css. Only the button and the settings show the choice itself. */
  function drawTheme() {
    if (state.view.name === "settings") drawAll();
    else put("top-bar", TopBar());
  }
  function applyTheme() {
    const system = darkSystem.matches ? "dark" : "light";
    document.documentElement.dataset.theme = state.theme === "system" ? system : state.theme;
    document.documentElement.dataset.palette = state.palette;
  }
  function setLanguage(language) {
    state.language = language;
    memory.set("language", language);
    document.documentElement.lang = language;
  }

  function readAddress() {
    const [, name, id] = location.hash.split("/");
    if (name === "chat" && Object.hasOwn(state.turns, id ?? "")) {
      const example = chats.find((chat) => chat.id === id);
      if (example) enterWorkspace(example.workspace ?? "home");
      return { name, id };
    }
    if (name !== "chat" && Object.hasOwn(VIEWS, name ?? "")) return { name };
    return { name: "chat", id: "new" };
  }

  function build() {
    document.getElementById("app").append(
      el("button", { type: "button", class: "skip", onclick: () => document.querySelector("main h1").focus() }),
      el("nav", { id: "sidebar", class: "sidebar" }),
      el("div", { id: "scrim", class: "scrim", hidden: true, onclick: () => setMenu(false) }),
      el("div", { id: "content", class: "content" },
        el("div", { id: "top-bar", class: "top-bar" }),
        el("div", { class: "workspace" },
          el("main", { id: "main" }),
          el("dialog", { id: "viewer", class: "viewer", "aria-labelledby": "viewer-title",
            oncancel: (event) => { event.preventDefault(); closeViewer(); } }))),
      announcer);
  }

  // Without this, the browser would open a file that is dropped here. It is never read.
  const hasFiles = (event) => event.dataTransfer?.types.includes("Files");
  addEventListener("dragover", (event) => { if (hasFiles(event)) event.preventDefault(); });
  addEventListener("drop", (event) => {
    if (!hasFiles(event)) return;
    event.preventDefault();
    if (document.querySelector("dialog:modal")) return;
    if (state.view.name === "chat") attach();
    else toast(t("notInPrototype"));
  });
  addEventListener("hashchange", () => {
    // A question of the last page is cancelled. Removing it does not run its action.
    document.querySelectorAll("dialog.confirm").forEach((dialog) => dialog.remove());
    state.view = readAddress();
    state.viewer = null;
    sendWithoutReview();
    drawViewer();
    drawSidebar();
    drawMain();
    if (state.menuOpen) setMenu(false);
    const isNew = state.view.id === "new" && state.turns.new.length === 0;
    (isNew ? document.getElementById("question") : document.querySelector("main h1")).focus();
  });
  addEventListener("keydown", (event) => {
    if (document.querySelector("dialog:modal")) return;
    if (event.key === "Escape" && state.menuOpen) setMenu(false);
    else if (event.key === "Escape" && state.viewer) closeViewer();
    else if ((event.ctrlKey || event.metaKey) && !event.shiftKey && !event.altKey && event.key.toLowerCase() === "k") {
      event.preventDefault();
      newChat();
      location.hash = "#/chat/new";
    }
  });
  narrow.addEventListener("change", () => { if (state.viewer) drawViewer(); });
  drawer.addEventListener("change", () => setMenu(false));
  darkSystem.addEventListener("change", () => { applyTheme(); drawTheme(); });

  // Update the clock and the steps of a waiting answer, see "Waiting".
  setInterval(() => document.querySelectorAll(".waiting").forEach((element) => element.tick()), 1000);
  state.view = readAddress();
  setLanguage(state.language);
  applyTheme();
  build();
  drawAll();
})();
