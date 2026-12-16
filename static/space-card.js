// Echo のホームと PC の接続ページで共有する、Muse Space カードの取得・描画・設定保存。
window.VoxSpace = (() => {
  const key = connection => `${connection.space}/${connection.kind}`;
  const compatible = connection => Boolean(connection?.version === 1 &&
    typeof connection.space === "string" && /^[a-z0-9][a-z0-9-]{0,79}$/.test(connection.space) &&
    ["card", "task-list"].includes(connection.kind));
  const sameAction = (left, right) => left.id === right.id && left.label === right.label;

  async function json(response) {
    let payload = {};
    try { payload = await response.json(); } catch {}
    return payload;
  }

  async function fetchCard(connection, {signal, operation} = {}) {
    const response = await fetch(operation ? "/api/space-card/run" : "/api/space-card", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify(operation ? {...connection, ...operation} : connection),
      signal,
    });
    const payload = await json(response);
    if (!response.ok) throw new Error(payload.error || payload.detail || "Museに接続できませんでした。");
    return payload;
  }

  async function readSettings() {
    const response = await fetch("/api/space-settings", {cache: "no-store"});
    if (!response.ok) throw new Error("接続設定を読み込めませんでした。");
    return json(response);
  }

  // revision が古ければ最新を読み直し、change を当て直して再送する。
  async function updateSettings(change, base) {
    let current = base || await readSettings();
    for (let attempt = 0; attempt < 3; attempt++) {
      const next = change(structuredClone(current));
      if (!next) return current;
      const response = await fetch("/api/space-settings", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({revision: current.revision, connections: next.connections, active: next.active}),
      });
      const payload = await json(response);
      if (response.ok) return payload;
      if (response.status !== 409) throw new Error(payload.error || payload.detail || "接続設定を保存できませんでした。");
      current = payload;
    }
    throw new Error("ほかの端末と同時に変更されました。もう一度お試しください。");
  }

  function renderCard(parent, card, {limit = Infinity} = {}) {
    const name = document.createElement("strong");
    name.textContent = card.title;
    const rows = document.createElement("ul");
    for (const item of card.items.slice(0, limit)) {
      const row = document.createElement("li");
      if (typeof item.done === "boolean") {
        const check = document.createElement("span");
        check.className = "space-card-check";
        check.textContent = item.done ? "✓" : "○";
        check.setAttribute("aria-label", item.done ? "完了" : "未完了");
        row.append(check);
      }
      const title = document.createElement("b");
      title.textContent = item.title;
      row.append(title);
      if (item.detail) {
        const detail = document.createElement("small");
        detail.textContent = item.detail;
        row.append(detail);
      }
      if (item.value) {
        const value = document.createElement("span");
        value.className = "space-card-value";
        value.textContent = item.value;
        row.append(value);
      }
      rows.append(row);
    }
    if (!card.items.length) {
      const empty = document.createElement("li");
      empty.className = "space-card-empty";
      empty.textContent = "項目はありません";
      rows.append(empty);
    }
    parent.replaceChildren(name, rows);
  }

  return {key, compatible, sameAction, fetchCard, readSettings, updateSettings, renderCard};
})();
