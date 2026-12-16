// Echo 側: PC で登録した Muse Space を、サーバーの共有設定から読んでホームに表示する。
(() => {
  const {key, sameAction, fetchCard, readSettings, updateSettings, renderCard} = window.VoxSpace;
  const element = id => document.getElementById(id);
  const home = element("spaceHome");
  const rail = element("timelineRail");
  const choices = element("spaceChoices");
  const sync = element("spaceSync");

  let settings = {revision: -1, connections: [], active: ""};
  let generation = 0;
  let refreshing = false;
  let executing = false;
  let switching = false;
  const actionStatus = document.createElement("p");
  actionStatus.className = "space-action-status";
  actionStatus.setAttribute("role", "status");

  const activeEntry = () => settings.connections.find(entry => key(entry.connection) === settings.active);

  function drawHome(card, entry) {
    renderCard(home, card);
    const actions = card.actions.filter(action => entry.actions.some(allowed => sameAction(action, allowed)));
    if (actions.length) {
      const buttons = document.createElement("div");
      buttons.className = "space-card-actions";
      for (const action of actions) {
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = action.label;
        button.disabled = executing;
        button.addEventListener("click", () => runAction(action, entry));
        buttons.append(button);
      }
      home.append(buttons);
    }
    home.append(actionStatus);
    home.classList.remove("stale");
    home.hidden = false;
    rail.hidden = true;
  }

  function showTimeline() {
    home.replaceChildren();
    home.hidden = true;
    rail.hidden = false;
  }

  async function refreshCard() {
    const entry = activeEntry();
    if (!entry || refreshing || executing || document.visibilityState === "hidden") return;
    refreshing = true;
    const requested = generation;
    try {
      const card = await fetchCard(entry.connection);
      if (requested === generation) drawHome(card, entry);
    } catch (error) {
      if (requested === generation && !home.hidden) {
        home.classList.add("stale");
        // まだ一度も読めていないときは「読み込み中」のままにせず、理由と再試行を出す
        const waiting = home.querySelector("li.space-waiting");
        if (waiting && window.VoxState) {
          waiting.replaceChildren(window.VoxState.note("error", error.message || "Museに接続できませんでした", () => {
            waiting.replaceChildren(window.VoxState.note("loading", "読み込んでいます…"));
            refreshCard();
          }));
        }
      }
    } finally {
      refreshing = false;
    }
  }

  async function runAction(action, entry) {
    if (executing) return;
    const requested = ++generation;
    executing = true;
    home.querySelectorAll("button").forEach(button => { button.disabled = true; });
    actionStatus.textContent = "実行中…";
    try {
      const card = await fetchCard(entry.connection, {operation: {
        action: action.id, label: action.label, requestId: crypto.randomUUID(),
      }});
      if (requested === generation) { actionStatus.textContent = "更新しました"; drawHome(card, entry); }
    } catch (error) {
      if (requested === generation) actionStatus.textContent = error.message;
    } finally {
      executing = false;
      if (requested === generation) home.querySelectorAll("button").forEach(button => { button.disabled = false; });
    }
  }

  function choice(id, title, detail) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "space-choice";
    button.setAttribute("role", "radio");
    button.setAttribute("aria-checked", String(settings.active === id));
    const name = document.createElement("b");
    name.textContent = title;
    const note = document.createElement("small");
    note.textContent = detail;
    button.append(name, note);
    button.addEventListener("click", () => activate(id));
    return button;
  }

  function drawChoices() {
    const rows = [choice("", "今日のタイムライン", "標準の表示")];
    for (const entry of settings.connections) {
      const allowed = entry.actions.length ? `操作 ${entry.actions.length}個` : "読み取りのみ";
      rows.push(choice(key(entry.connection), entry.title, `${entry.connection.space} · ${allowed}`));
    }
    choices.replaceChildren(...rows);
    sync.textContent = settings.connections.length
      ? "Museで作ったSpaceの情報を、ホームの右側に表示します。"
      : "まだSpaceは登録されていません。PCから追加してください。";
  }

  function apply(next) {
    next = {...next, connect_url: next.connect_url ?? settings.connect_url};
    element("spaceConnectUrl").textContent = (next.connect_url || `${location.host}/connect`).replace(/^https?:\/\//, "");
    const before = activeEntry();
    settings = next;
    const after = activeEntry();
    drawChoices();
    const changed = JSON.stringify(before) !== JSON.stringify(after);
    if (!changed) return;
    generation++;
    actionStatus.textContent = "";
    if (!after) return showTimeline();
    home.hidden = false;
    rail.hidden = true;
    home.classList.add("loading");
    renderCard(home, {title: after.title, items: [], actions: []});
    const waiting = home.querySelector("li");
    if (waiting) {
      waiting.className = "space-waiting";
      waiting.replaceChildren(window.VoxState ? window.VoxState.note("loading", "読み込んでいます…") : "読み込み中…");
    }
    refreshCard().finally(() => home.classList.remove("loading"));
  }

  async function activate(id) {
    if (switching || settings.active === id) return;
    switching = true;
    sync.textContent = "切り替え中…";
    try {
      apply(await updateSettings(current =>
        current.connections.some(entry => key(entry.connection) === id) || id === ""
          ? {...current, active: id} : null, settings));
    } catch (error) {
      sync.textContent = error.message;
    } finally {
      switching = false;
    }
  }

  async function poll() {
    if (document.visibilityState === "hidden") return;
    try {
      const next = await readSettings();
      if (next.revision !== settings.revision) apply(next);
    } catch {
      if (!settings.connections.length) sync.textContent = "接続設定を読み込めませんでした。";
    }
  }

  poll();
  setInterval(poll, 4000);
  setInterval(refreshCard, 15000);
  document.addEventListener("visibilitychange", () => { poll(); refreshCard(); });
})();
