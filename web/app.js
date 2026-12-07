const $ = (selector) => document.querySelector(selector);
const selected = new Set();
let episodes = [];

async function api(url, options = {}) {
  options.headers = { ...(options.headers || {}) };
  const key = localStorage.getItem("babyMamaDashboardKey");
  if (key) options.headers.Authorization = `Bearer ${key}`;
  let response = await fetch(url, options);
  if (response.status === 401 && !key) {
    const entered = prompt("Enter the dashboard API key configured by the administrator:");
    if (entered) {
      localStorage.setItem("babyMamaDashboardKey", entered);
      options.headers.Authorization = `Bearer ${entered}`;
      response = await fetch(url, options);
    }
  }
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.detail || response.statusText);
  return body;
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, c => ({
    "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"
  }[c]));
}

function renderEpisodes() {
  const season = $("#season").value;
  const term = $("#search").value.toLowerCase();
  const visible = episodes.filter(ep =>
    (season === "all" || String(ep.season) === season) &&
    (ep.title + " " + ep.summary + " " + ep.episode_id).toLowerCase().includes(term)
  );
  $("#episodes").innerHTML = visible.map(ep => `
    <label class="episode">
      <input type="checkbox" data-id="${ep.episode_id}" ${selected.has(ep.episode_id) ? "checked" : ""}>
      <div><div class="tag">S${String(ep.season).padStart(2,"0")} · ${ep.episode_id}</div>
      <h3>${escapeHtml(ep.title)}</h3><p>${escapeHtml(ep.summary)}</p>
      <p><b>Learning:</b> ${escapeHtml(ep.learning_moment)}</p></div>
    </label>`).join("") || '<p class="muted">No matching episodes.</p>';
  document.querySelectorAll(".episode input").forEach(box => box.addEventListener("change", () => {
    if (box.checked) selected.add(box.dataset.id); else selected.delete(box.dataset.id);
    updateBatchButton();
  }));
  updateBatchButton();
}

function updateBatchButton() {
  $("#create-batch").disabled = selected.size < 1 || selected.size > 10;
  $("#create-batch").textContent = `Create batch (${selected.size})`;
}

function renderConfiguration(data) {
  const items = [
    ["Backend", true, "API is responding."],
    ["Episode scripts", true, "100 individual story outlines create a six-scene screenplay, voice lines, shot list and social copy."],
    ["Voice generation", data.voice_generation_available, data.voice_generation_available ? "Voice service and FFmpeg are available; use Generate voice on a queued episode." : "Install requirements-media.txt and FFmpeg to create audio."],
    ["AI video generation", false, "Not connected. Animated scene generation still requires an authorized provider and model; API access may cost extra."],
    ["YouTube", data.youtube_configured, data.youtube_configured ? "OAuth client file is present; token flow is completed on the server." : "Add OAuth client JSON and authorize a channel owner."],
    ["Instagram Reels", data.instagram_configured, data.instagram_configured ? "Required Meta environment fields are present." : "Add professional account ID, API version, access token and public media URL."],
    ["Cloud media hosting", data.public_media_configured, data.public_media_configured ? "Public media URL base is configured." : "Required for Instagram to fetch your video files."],
    ["Automatic publishing", data.auto_publish_enabled, data.auto_publish_enabled ? "Armed. It runs after both video files pass QA, when the global publishing switch and all platform credentials are ready." : "Set AUTO_PUBLISH=true to arm the configured platform list."],
    ["Automatic publishing readiness", data.automatic_publishing_ready, data.automatic_publishing_ready ? "All configured platforms are ready for automatic posting after QA." : `Waiting for: ${(data.missing_platforms || []).join(", ") || "the global publishing switch or AUTO_PUBLISH setting"}.`],
    ["Publishing switch", data.publishing_enabled, data.publishing_enabled ? "Enabled. Check platform settings before release." : "Off by default; turn on only after credentials and adult account-owner review."]
  ];
  $("#configuration").innerHTML = items.map(([name, ok, detail]) => `
    <div class="config-item"><b>${escapeHtml(name)}</b><small>${escapeHtml(detail)}</small>
    <span class="state ${ok ? "ok" : "warn"}">${ok ? "CONFIGURED" : "NEEDS SETUP"}</span></div>`).join("");
}

async function refresh() {
  try {
    const [dashboard, config, eps, jobs] = await Promise.all([
      api("/api/dashboard"), api("/api/configuration"), api("/api/episodes"), api("/api/jobs")
    ]);
    episodes = eps;
    $("#health").textContent = "System online";
    $("#metric-episodes").textContent = dashboard.episodes;
    $("#metric-jobs").textContent = dashboard.jobs;
    $("#metric-active").textContent = jobs.filter(j => ["queued","scripting","awaiting_assets","rendering"].includes(j.status)).length;
    $("#metric-publishing").textContent = dashboard.publishing_enabled ? "Enabled" : "Off";
    renderConfiguration(config);
    const old = $("#season").value;
    $("#season").innerHTML = '<option value="all">All seasons</option>' +
      [...new Set(eps.map(ep => ep.season))].map(s => `<option value="${s}">Season ${s}</option>`).join("");
    $("#season").value = old;
    renderEpisodes();
    renderJobs(jobs);
  } catch (error) {
    $("#health").textContent = "Connection error";
    console.error(error);
  }
}

function renderJobs(jobs) {
  $("#jobs").innerHTML = jobs.map(job => `
    <div class="job" data-job="${job.job_id}">
      <div class="job-top"><div><strong>${escapeHtml(job.episode_title)}</strong>
      <small>${job.job_id.slice(0,8)} · ${escapeHtml(job.stage)} ${job.error ? "· " + escapeHtml(job.error) : ""}</small></div>
      <span class="pill">${escapeHtml(job.status.replaceAll("_"," "))}</span></div>
      <div class="job-actions">
        <label>Full episode · 16:9<input type="file" accept="video/mp4" data-upload="master_video"></label>
        <label>Short/Reel · 9:16<input type="file" accept="video/mp4" data-upload="vertical_video"></label>
        <label>Scene 1<input type="file" accept="video/mp4" data-upload="scene_01"></label>
        <label>Scene 2<input type="file" accept="video/mp4" data-upload="scene_02"></label>
        <label>Scene 3<input type="file" accept="video/mp4" data-upload="scene_03"></label>
        <label>Scene 4<input type="file" accept="video/mp4" data-upload="scene_04"></label>
        <label>Scene 5<input type="file" accept="video/mp4" data-upload="scene_05"></label>
        <label>Scene 6<input type="file" accept="video/mp4" data-upload="scene_06"></label>
        <label>Baby Mama reference · PNG<input type="file" accept="image/png" data-character-upload="baby_mama"></label>
        <label>Baby Papa reference · PNG<input type="file" accept="image/png" data-character-upload="baby_papa"></label>
        <label>Bingo reference · PNG<input type="file" accept="image/png" data-character-upload="bingo"></label>
        <label>Mimi reference · PNG<input type="file" accept="image/png" data-character-upload="mimi"></label>
        <label>Ducky reference · PNG<input type="file" accept="image/png" data-character-upload="ducky"></label>
        <label>Lulu reference · PNG<input type="file" accept="image/png" data-character-upload="lulu"></label>
        <label>Teddy reference · PNG<input type="file" accept="image/png" data-character-upload="teddy"></label>
        <button class="button button-small" data-assemble>Assemble episode + Short</button>
        <button class="button button-small" data-download="master">Download YouTube master</button>
        <button class="button button-small" data-download="short">Download vertical Short</button>
        <button class="button button-small" data-check>Run quality check</button>
        <button class="button button-small" data-script>Open script</button>
        <button class="button button-small" data-pack>Download production pack</button>
        <button class="button button-small" data-voice>Generate voice</button>
        <button class="button button-small" data-play-voice>Play voice</button>
      </div><div class="job-message" aria-live="polite"></div>
    </div>`).join("") || '<p class="muted">No production jobs yet.</p>';

  document.querySelectorAll(".job[data-job]").forEach(card => {
    card.querySelectorAll("[data-upload]").forEach(input => input.addEventListener("change", async () => {
      if (!input.files || !input.files[0]) return;
      const message = card.querySelector(".job-message");
      const data = new FormData();
      data.append("asset_type", input.dataset.upload);
      data.append("file", input.files[0]);
      try {
        message.textContent = "Uploading video…";
        const uploaded = await api(`/api/jobs/${card.dataset.job}/assets`, {method:"POST", body:data});
        if (uploaded.quality_check) {
          const qc = uploaded.quality_check;
          message.textContent = qc.passed
            ? `Both formats passed QA. Automatic publishing: ${qc.auto_publish?.state || "not armed"}.`
            : `Upload saved; QA blocked: ${[...(qc.master?.blockers || []), ...(qc.vertical?.blockers || [])].join(" ")}`;
        } else {
          message.textContent = "Upload complete. Add the other format to run QA automatically.";
        }
        await refresh();
      } catch (error) { message.textContent = error.message; }
    }));
    card.querySelectorAll("[data-download]").forEach(button => button.addEventListener("click", async () => {
      const message = card.querySelector(".job-message");
      try {
        message.textContent = "Preparing download…";
        const endpoint = "/api/jobs/" + card.dataset.job + "/render/" + button.dataset.download;
        const key = localStorage.getItem("babyMamaDashboardKey");
        const response = await fetch(endpoint, {headers: key ? {Authorization: "Bearer " + key} : {}});
        if (!response.ok) throw new Error("Render is not ready yet.");
        const url = URL.createObjectURL(await response.blob());
        const link = document.createElement("a");
        link.href = url;
        link.download = button.dataset.download === "master" ? "baby-mama-master.mp4" : "baby-mama-short.mp4";
        link.click();
        URL.revokeObjectURL(url);
        message.textContent = "Download started.";
      } catch (error) { message.textContent = error.message; }
    }));
    card.querySelectorAll("[data-character-upload]").forEach(input => input.addEventListener("change", async () => {
      if (!input.files || !input.files[0]) return;
      const message = card.querySelector(".job-message");
      const data = new FormData();
      data.append("character_id", input.dataset.characterUpload);
      data.append("file", input.files[0]);
      try {
        message.textContent = `Uploading ${input.dataset.characterUpload} character reference…`;
        const result = await api(`/api/jobs/${card.dataset.job}/character-reference`, {method:"POST", body:data});
        message.textContent = `Character reference saved: ${result.character_id}.`;
      } catch (error) { message.textContent = error.message; }
    }));
    card.querySelector("[data-assemble]").addEventListener("click", async () => {
      const message = card.querySelector(".job-message");
      try {
        message.textContent = "Assembling six scenes, full narration and separate vertical Short…";
        const result = await api(`/api/jobs/${card.dataset.job}/assemble`, {method:"POST"});
        const qc = result.quality_check;
        message.textContent = qc.passed
          ? "Both exports passed technical QA. Review the finished files before any release."
          : "Assembly finished but QA is blocked: " + [...qc.master.blockers, ...qc.vertical.blockers].join(" ");
        await refresh();
      } catch (error) { message.textContent = error.message; }
    });
    card.querySelector("[data-check]").addEventListener("click", async () => {
      const message = card.querySelector(".job-message");
      try {
        message.textContent = "Checking files…";
        const report = await api(`/api/jobs/${card.dataset.job}/quality-check`, {method:"POST"});
        message.textContent = report.passed ? (report.auto_publish ? `Both formats passed QA. Automatic publishing: ${report.auto_publish.state}.` : "Both formats passed technical checks.") :
          "Blocked: " + [...report.master.blockers, ...report.vertical.blockers].join(" ");
        await refresh();
      } catch (error) { message.textContent = error.message; }
    });

    card.querySelector("[data-pack]").addEventListener("click", async () => {
      try {
        const key = localStorage.getItem("babyMamaDashboardKey");
        const headers = key ? {Authorization: `Bearer ${key}`} : {};
        const response = await fetch(`/api/jobs/${card.dataset.job}/production-pack`, {headers});
        if (!response.ok) throw new Error("Production pack is not ready.");
        const url = URL.createObjectURL(await response.blob());
        const link = document.createElement("a");
        link.href = url; link.download = "production-pack.zip"; link.click();
        URL.revokeObjectURL(url);
      } catch (error) { card.querySelector(".job-message").textContent = error.message; }
    });
    card.querySelector("[data-voice]").addEventListener("click", async () => {
      const message = card.querySelector(".job-message");
      try {
        message.textContent = "Generating AI voice and subtitles…";
        const result = await api(`/api/jobs/${card.dataset.job}/voice`, {method:"POST"});
        message.textContent = `Episode voice ready (${result.duration_seconds}s); separate Short voice ready (${result.short_duration_seconds}s). Use Play voice to review the full narration.`;
      } catch (error) { message.textContent = error.message; }
    });
    card.querySelector("[data-play-voice]").addEventListener("click", async () => {
      const key = localStorage.getItem("babyMamaDashboardKey");
      const headers = key ? {Authorization: `Bearer ${key}`} : {};
      try {
        const response = await fetch(`/api/jobs/${card.dataset.job}/voice`, {headers});
        if (!response.ok) throw new Error("Generate the voice track first.");
        const blob = await response.blob();
        const url = URL.createObjectURL(blob);
        const audio = new Audio(url);
        await audio.play();
        audio.addEventListener("ended", () => URL.revokeObjectURL(url), {once:true});
      } catch (error) { card.querySelector(".job-message").textContent = error.message; }
    });

    card.querySelector("[data-script]").addEventListener("click", async () => {
      const key = localStorage.getItem("babyMamaDashboardKey");
      const headers = key ? {Authorization:`Bearer ${key}`} : {};
      try {
        let response = await fetch(`/api/jobs/${card.dataset.job}/script`, {headers});
        if (response.status === 401 && !key) {
          const entered = prompt("Enter the dashboard API key:");
          if (entered) {
            localStorage.setItem("babyMamaDashboardKey", entered);
            response = await fetch(`/api/jobs/${card.dataset.job}/script`, {headers:{Authorization:`Bearer ${entered}`}});
          }
        }
        if (!response.ok) throw new Error("Script is not ready yet.");
        const url = URL.createObjectURL(await response.blob());
        window.open(url, "_blank", "noopener");
        setTimeout(() => URL.revokeObjectURL(url), 60000);
      } catch (error) { card.querySelector(".job-message").textContent = error.message; }
    });
  });
}

$("#set-key").addEventListener("click", () => {
  const key = prompt("Enter dashboard API key. Leave blank to clear it:");
  if (key === null) return;
  if (key) localStorage.setItem("babyMamaDashboardKey", key);
  else localStorage.removeItem("babyMamaDashboardKey");
  refresh();
});
$("#refresh").addEventListener("click", refresh);
$("#season").addEventListener("change", renderEpisodes);
$("#search").addEventListener("input", renderEpisodes);
$("#create-batch").addEventListener("click", async () => {
  try {
    const result = await api("/api/jobs/batch", {
      method:"POST", headers:{"Content-Type":"application/json"},
      body:JSON.stringify({episode_ids:[...selected]})
    });
    selected.clear();
    alert(`${result.jobs.length} job(s) added to the production queue.`);
    refresh();
  } catch (error) { alert(error.message); }
});
refresh();
setInterval(refresh, 12000);
