// PC 側: Muse への依頼文の作成、接続テスト、Echo との共有設定への登録・解除。
(() => {
  const {key, compatible, sameAction, fetchCard, readSettings, updateSettings, renderCard} = window.VoxSpace;
  const $ = id => document.getElementById(id);
  let settings = {revision: -1, connections: [], active: ""};
  let checked = null;
  let controller = null;

  // ---- 1. 依頼文 ----
  function buildRequest() {
    const space = $("spaceName").value.trim();
    const want = $("spaceWant").value.trim();
    const wantActions = $("wantActions").checked;
    const actions = $("spaceActions").value.trim();
    if (!space || !want) return "";
    const lines = [
      `私のMuse Space「${space}」の情報を、VoxMate（Echo Show 5のホーム画面）にカードとして表示したいです。`,
      `「${space}」という名前またはslugのSpaceが見つからない、または複数ある場合は、作業を始める前に私に確認してください。`,
      "",
      `カードに出したい内容: ${want}`,
      "",
      "■ 読み取り用アクション",
      "このSpaceにサーバーアクション voxmateCard を追加してください。引数は空オブジェクトです。新しいデータベースは作らず、Spaceの既存データから必要な情報だけを読み、次の形式で返してください。",
      "",
      '{"version":1,"title":"カード名","items":[{"id":"安定した識別子","title":"表示する名前","detail":"補足","value":"数値や時刻"}]}',
      "",
      "- title と、各項目の id・title は必須です。detail（補足）、value（右端に出す短い文字列）、done（完了状態を持つデータだけ。真偽値）は任意で、不要なら省略します。",
      "- 文字数の上限: カード名とIDは80、項目名は120、補足は80、値は32。IDは重複させず、項目は最大200件、表示したい順に並べます。",
      "- Echoの画面は小さいので、上から3〜4件で要点が伝わる順序にしてください。",
      "- 認証情報や表示に不要な個人情報は含めないでください。",
    ];
    if (wantActions && actions) {
      lines.push(
        "",
        "■ 操作ボタン",
        `ホームから次の操作をしたいです: ${actions}`,
        'voxmateCard の応答に actions:[{"id":"操作ID","label":"押すと何が起きるかが分かる短い名前"}] を加えてください。IDは半角小文字の英数字・ハイフン・アンダースコアで48文字まで、ラベルは32文字まで、操作は4個までです。',
        "あわせてサーバーアクション voxmateRun({actionId, requestId}) を追加してください。actions に載せた操作だけを実行し、同じ requestId の再送では処理を繰り返さず、成功時は {\"ok\":true} を返します。削除など取り消せない操作や確認が必要な操作は含めないでください。",
      );
    }
    lines.push(
      "",
      "■ 仕上げ",
      "既存の機能とアクセス制限はそのまま維持し、非公開のままビルドしてください。voxmateCard を実際に呼んで形式どおりに返ることを確認できたら、最後に次の接続情報だけを返してください（space はこのSpaceの実際のslugです）。",
      "",
      '{"version":1,"space":"このSpaceのslug","kind":"card"}',
    );
    return lines.join("\n");
  }
  function updateRequest() {
    const text = buildRequest();
    $("requestText").value = text;
    $("copyRequest").disabled = !text;
    $("requestState").textContent = text ? "このままMuseのチャットに貼り付けてください。" : "Spaceと内容を入力してください。";
  }
  $("requestForm").addEventListener("input", updateRequest);
  $("wantActions").addEventListener("change", () => {
    $("actionsField").hidden = !$("wantActions").checked;
    updateRequest();
  });
  $("requestForm").addEventListener("submit", event => event.preventDefault());
  $("copyRequest").onclick = async () => {
    try {
      await navigator.clipboard.writeText($("requestText").value);
      $("requestState").textContent = "コピーしました。Museのチャットに貼り付けてください。";
    } catch {
      $("requestText").select();
      $("requestState").textContent = "選択した依頼文をコピーしてください。";
    }
  };

  // ---- 2. 接続情報の読み取り ----
  function parseConnection(text) {
    const candidates = [text.trim(), ...(text.match(/\{[^{}]*\}/g) || [])];
    for (const candidate of candidates) {
      try {
        const value = JSON.parse(candidate);
        if (compatible(value)) return {version: 1, space: value.space, kind: value.kind};
      } catch {}
    }
    return null;
  }
  function resetPreview() {
    controller?.abort();
    checked = null;
    $("previewArea").hidden = true;
    $("previewEmpty").hidden = false;
  }
  $("connectText").addEventListener("input", () => {
    resetPreview();
    const connection = parseConnection($("connectText").value);
    $("detected").hidden = !connection;
    $("detected").textContent = connection ? `接続先 ${connection.space}` : "";
    $("connectState").textContent = $("connectText").value.trim() && !connection
      ? "接続情報が見つかりません。Museの返答の {\"version\":1, …} の部分を貼り付けてください。" : "";
  });
  $("connectForm").onsubmit = async event => {
    event.preventDefault();
    const connection = parseConnection($("connectText").value);
    if (!connection) {
      $("connectState").textContent = "接続情報が見つかりません。Museの返答の {\"version\":1, …} の部分を貼り付けてください。";
      return;
    }
    resetPreview();
    const attempt = new AbortController();
    controller = attempt;
    $("testConnect").disabled = true;
    $("connectState").textContent = "Museに接続中…（最大30秒ほどかかります）";
    try {
      const card = await fetchCard(connection, {signal: attempt.signal});
      if (attempt.signal.aborted) return;
      showPreview(connection, card);
      $("connectState").textContent = "接続できました。";
    } catch (error) {
      if (!attempt.signal.aborted) $("connectState").textContent = error.message;
    } finally {
      $("testConnect").disabled = false;
    }
  };

  // ---- 3. プレビューと登録 ----
  function showPreview(connection, card) {
    const existing = settings.connections.find(entry => key(entry.connection) === key(connection));
    renderCard($("previewCard"), card);
    $("factSpace").textContent = connection.space;
    $("factItems").textContent = card.items.length > 4
      ? `${card.items.length}件（Echoでは上から順に表示し、残りはスクロール）` : `${card.items.length}件`;
    const list = $("permissionList");
    list.replaceChildren();
    const inputs = card.actions.map(action => {
      const label = document.createElement("label");
      label.className = "check";
      const input = document.createElement("input");
      input.type = "checkbox";
      input.checked = Boolean(existing?.actions.some(allowed => sameAction(action, allowed)));
      label.append(input, document.createTextNode(action.label));
      list.append(label);
      return {input, action};
    });
    const drawButtons = () => {
      renderCard($("previewCard"), card);
      const allowed = inputs.filter(row => row.input.checked);
      if (!allowed.length) return;
      const buttons = document.createElement("div");
      buttons.className = "space-card-actions";
      for (const row of allowed) {
        const button = document.createElement("button");
        button.type = "button";
        button.tabIndex = -1;
        button.textContent = row.action.label;
        buttons.append(button);
      }
      $("previewCard").append(buttons);
    };
    inputs.forEach(row => row.input.addEventListener("change", drawButtons));
    drawButtons();
    $("entryName").value = existing?.title || $("spaceName").value.trim() || card.title;
    $("permissions").hidden = !inputs.length;
    $("showNow").checked = !existing || settings.active === key(connection);
    $("saveConnect").textContent = existing ? "設定を更新する" : "登録する";
    checked = {connection, card, inputs};
    $("previewEmpty").hidden = true;
    $("previewArea").hidden = false;
    $("stepPreview").scrollIntoView({behavior: "smooth", block: "start"});
  }
  $("saveConnect").onclick = async () => {
    if (!checked) return;
    const {connection, card, inputs} = checked;
    const entry = {connection, title: $("entryName").value.trim() || card.title, actions: inputs.filter(row => row.input.checked).map(row => row.action)};
    const id = key(connection);
    const showNow = $("showNow").checked;
    $("saveConnect").disabled = true;
    try {
      const next = await updateSettings(current => {
        const exists = current.connections.some(item => key(item.connection) === id);
        if (!exists && current.connections.length >= 15) throw new Error("登録できるSpaceは15件までです。");
        current.connections = exists
          ? current.connections.map(item => key(item.connection) === id ? entry : item)
          : [...current.connections, entry];
        if (showNow) current.active = id;
        return current;
      }, settings);
      drawRegistered(next);
      resetPreview();
      $("connectText").value = "";
      $("detected").hidden = true;
      $("connectState").textContent = showNow ? `「${entry.title}」を登録し、Echoに表示しました。` : `「${entry.title}」を登録しました。`;
      $("registeredTitle").scrollIntoView({behavior: "smooth", block: "start"});
    } catch (error) {
      $("connectState").textContent = error.message;
    } finally {
      $("saveConnect").disabled = false;
    }
  };

  // ---- 登録済みの一覧 ----
  function button(text, onClick, className = "") {
    const element = document.createElement("button");
    element.type = "button";
    element.textContent = text;
    element.className = className;
    element.onclick = onClick;
    return element;
  }
  async function change(mutator, message) {
    try {
      drawRegistered(await updateSettings(mutator, settings));
      $("syncState").textContent = message;
    } catch (error) {
      $("syncState").textContent = error.message;
    }
  }
  function drawRegistered(next) {
    settings = next;
    const list = $("registeredList");
    const rows = settings.connections.map(entry => {
      const id = key(entry.connection);
      const row = document.createElement("li");
      const info = document.createElement("div");
      const title = document.createElement("b");
      title.textContent = entry.title;
      const meta = document.createElement("small");
      meta.textContent = `${entry.connection.space} · ${entry.actions.length ? entry.actions.map(action => action.label).join("、") : "読み取りのみ"}`;
      info.append(title, meta);
      const tools = document.createElement("div");
      tools.className = "tools";
      if (settings.active === id) {
        const badge = document.createElement("span");
        badge.className = "badge";
        badge.textContent = "Echoに表示中";
        tools.append(badge, button("表示をやめる", () => change(current => ({...current, active: ""}), "Echoは今日のタイムラインに戻りました。")));
      } else {
        tools.append(button("Echoに表示", () => change(current =>
          current.connections.some(item => key(item.connection) === id) ? {...current, active: id} : null,
        `「${entry.title}」をEchoに表示しました。`)));
      }
      tools.append(button("内容と操作を確認", () => {
        $("connectText").value = JSON.stringify(entry.connection);
        $("connectText").dispatchEvent(new Event("input"));
        $("connectForm").requestSubmit();
      }));
      tools.append(button("解除", () => {
        if (!confirm(`「${entry.title}」の登録を解除しますか？\nMuse側のSpaceとデータは変わりません。`)) return;
        change(current => ({
          ...current,
          connections: current.connections.filter(item => key(item.connection) !== id),
          active: current.active === id ? "" : current.active,
        }), `「${entry.title}」の登録を解除しました。`);
      }, "danger"));
      row.append(info, tools);
      return row;
    });
    if (!rows.length) {
      const empty = document.createElement("li");
      empty.className = "empty";
      empty.textContent = "まだありません。下の手順で追加します。";
      rows.push(empty);
    }
    list.replaceChildren(...rows);
  }
  async function poll() {
    if (document.visibilityState === "hidden") return;
    try {
      const next = await readSettings();
      if (next.revision !== settings.revision) drawRegistered(next);
    } catch {
      $("syncState").textContent = "VoxMateに接続できません。";
    }
  }
  poll();
  setInterval(poll, 5000);
  document.addEventListener("visibilitychange", poll);
  updateRequest();
})();
