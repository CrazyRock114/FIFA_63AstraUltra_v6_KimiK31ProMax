(() => {
  const data = JSON.parse(document.getElementById("voice-data").textContent);
  const clips = data.clips;
  const query = document.getElementById("query");
  const lang = document.getElementById("lang");
  const event = document.getElementById("event");
  const perPage = document.getElementById("perPage");
  const status = document.getElementById("status");
  let filtered = clips;
  let page = 0;
  let context = null;
  let sources = [];
  let ticket = 0;
  let cancelCurrent = null;
  const state = globalThis.VoiceLibraryState = { decision: "idle", completed: 0, segments: 0, clipIds: [] };
  const eventKeys = [...new Set(clips.flatMap(clip => clip.refs.map(ref => ref.eventKey)))].sort();
  for (const key of eventKeys) {
    const option = document.createElement("option");
    option.value = key;
    option.textContent = key;
    event.append(option);
  }
  const params = new URLSearchParams(location.search);
  query.value = params.get("q") || "";
  lang.value = params.get("lang") || "";
  event.value = params.get("event") || "";
  page = Math.max(0, (Number(params.get("page")) || 1) - 1);
  function audioContext() {
    if (!context) context = new (window.AudioContext || window.webkitAudioContext)();
    return context;
  }
  async function decode(clip) {
    const bytes = Uint8Array.from(atob(clip.audio), char => char.charCodeAt(0));
    return audioContext().decodeAudioData(bytes.buffer);
  }
  function stop(message = "已停止") {
    ticket++;
    const cancel = cancelCurrent;
    cancelCurrent = null;
    cancel?.(new Error("interrupted"));
    for (const source of sources) {
      try { source.stop(); } catch {}
    }
    sources = [];
    state.decision = "stopped";
    state.clipIds = [];
    status.textContent = message;
    document.querySelectorAll(".clip.playing").forEach(row => row.classList.remove("playing"));
  }
  async function playItems(items) {
    if (!items.length) return;
    stop("");
    const mine = ++ticket;
    Object.assign(state, {
      decision: "loading",
      completed: 0,
      segments: items.length,
      clipIds: items.map(item => item.id),
      requestedAt: performance.now(),
    });
    try {
      const ctx = audioContext();
      await ctx.resume();
      const buffers = await Promise.all(items.map(decode));
      if (mine !== ticket) return;
      await new Promise((resolve, reject) => {
        cancelCurrent = reject;
        sources = [];
        let start = ctx.currentTime + 0.025;
        state.startedAt = performance.now();
        state.audioStart = start;
        state.decision = "playing";
        for (const [index, buffer] of buffers.entries()) {
          const source = ctx.createBufferSource();
          source.buffer = buffer;
          source.connect(ctx.destination);
          source.onended = () => {
            if (mine !== ticket) return;
            state.completed = Math.max(state.completed, index + 1);
            if (index === items.length - 1) {
              cancelCurrent = null;
              sources = [];
              state.decision = "ended";
              state.endedAt = performance.now();
              state.audioEnd = ctx.currentTime;
              status.textContent = `播放完成 · ${items.length} 条 · ${items.map(item => item.text).join(" / ")}`;
              document.querySelectorAll(".clip.playing").forEach(row => row.classList.remove("playing"));
              resolve();
            } else {
              status.textContent = `正在播放 ${index + 2}/${items.length} · ${items[index + 1].text}`;
            }
          };
          sources.push(source);
          source.start(start);
          start += buffer.duration + 0.12;
        }
        status.textContent = `正在播放 1/${items.length} · ${items[0].text}`;
        for (const row of document.querySelectorAll("[data-clip-id]")) {
          row.classList.toggle("playing", state.clipIds.includes(row.dataset.clipId));
        }
      });
    } catch (error) {
      if (mine !== ticket) return;
      if (error.message !== "interrupted") {
        console.error("[Striker] Voice library playback failed", error);
        state.decision = "error";
        status.textContent = "播放失败，请检查浏览器音频设置";
      }
    }
  }
  function pageItems() {
    const size = Number(perPage.value);
    return filtered.slice(page * size, page * size + size);
  }
  function updateURL() {
    const params = new URLSearchParams();
    if (query.value) params.set("q", query.value);
    if (lang.value) params.set("lang", lang.value);
    if (event.value) params.set("event", event.value);
    if (page) params.set("page", String(page + 1));
    try { history.replaceState(null, "", `${location.pathname}${params.size ? "?" + params : ""}`); } catch {}
  }
  function render() {
    const text = query.value.trim().toLocaleLowerCase();
    filtered = clips.filter(clip => {
      if (lang.value && clip.lang !== lang.value) return false;
      if (event.value && !clip.refs.some(ref => ref.eventKey === event.value)) return false;
      if (!text) return true;
      return `${clip.text} ${clip.id} ${clip.voice} ${clip.refs.map(ref => ref.eventKey).join(" ")}`.toLocaleLowerCase().includes(text);
    });
    const size = Number(perPage.value);
    const pages = Math.max(1, Math.ceil(filtered.length / size));
    page = Math.max(0, Math.min(page, pages - 1));
    document.getElementById("count").textContent = `筛选 ${filtered.length} / ${clips.length} 条`;
    document.getElementById("page").textContent = `${page + 1} / ${pages} 页`;
    document.getElementById("prev").disabled = page === 0;
    document.getElementById("next").disabled = page >= pages - 1;
    document.getElementById("playPage").disabled = !filtered.length;
    const list = document.getElementById("list");
    list.replaceChildren();
    const items = pageItems();
    if (!items.length) {
      const empty = document.createElement("div");
      empty.className = "empty";
      empty.textContent = "没有匹配的解说文案";
      list.append(empty);
    }
    for (const clip of items) {
      const row = document.createElement("article");
      row.className = "clip" + (state.clipIds.includes(clip.id) && state.decision === "playing" ? " playing" : "");
      row.dataset.clipId = clip.id;
      const play = document.createElement("button");
      play.className = "play";
      play.type = "button";
      play.textContent = "播放";
      play.setAttribute("aria-label", `播放：${clip.text}`);
      play.addEventListener("click", () => playItems([clip]));
      const body = document.createElement("div");
      const title = document.createElement("p");
      title.className = "text";
      title.textContent = clip.text;
      const meta = document.createElement("div");
      meta.className = "meta";
      meta.textContent = `${clip.lang === "zh" ? "中文" : "English"} · ${clip.id} · ${clip.voice} · ${clip.rate || "original"} · ${(clip.durationMs / 1000).toFixed(2)}s`;
      const refs = document.createElement("div");
      refs.className = "refs";
      refs.textContent = clip.refs.map(ref => `${ref.eventKey}[${ref.variantIndex + 1}]`).join(" · ");
      body.append(title, meta, refs);
      const duration = document.createElement("span");
      duration.className = "duration";
      duration.textContent = clip.lang === "zh" ? "云健 +15%" : "英文原版";
      row.append(play, body, duration);
      list.append(row);
    }
    updateURL();
  }
  query.addEventListener("input", () => { page = 0; stop(); render(); });
  lang.addEventListener("change", () => { page = 0; stop(); render(); });
  event.addEventListener("change", () => { page = 0; stop(); render(); });
  perPage.addEventListener("change", () => { page = 0; stop(); render(); });
  document.getElementById("prev").addEventListener("click", () => { page--; stop(""); render(); });
  document.getElementById("next").addEventListener("click", () => { page++; stop(""); render(); });
  document.getElementById("stop").addEventListener("click", () => stop());
  document.getElementById("playPage").addEventListener("click", () => playItems(pageItems()));
  document.getElementById("export").addEventListener("click", () => {
    const output = filtered.map(clip => ({ ...clip, audio: undefined }));
    const blob = new Blob([JSON.stringify({ voice: "zh-CN-YunjianNeural", rate: "+15%", clips: output }, null, 2)], { type: "application/json;charset=utf-8" });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = "striker-voice-selection.json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    status.textContent = `已导出 ${filtered.length} 条文案清单`;
  });
  document.addEventListener("visibilitychange", () => document.hidden && stop());
  globalThis.VoiceLibrary = {
    clips,
    state,
    stop,
    play: id => {
      const clip = clips.find(item => item.id === id);
      if (!clip) throw new Error("Unknown clip ID");
      return playItems([clip]);
    },
    playPage: () => playItems(pageItems()),
    filter: options => {
      if (options.query !== undefined) query.value = options.query;
      if (options.lang !== undefined) lang.value = options.lang;
      if (options.event !== undefined) event.value = options.event;
      page = 0;
      stop("");
      render();
      return filtered.map(item => item.id);
    },
  };
  render();
})();
