"use strict";

(() => {
  const byId = id => document.getElementById(id);
  const form = byId("access");
  let token = null;
  let session = 0;
  let pendingRequest = null;
  let pollTimer;
  let generationCost;
  const generate = byId("generate");
  const submit = generate.querySelector("button");
  const pages = {jobs: 0, credits: 0};

  function notify(message) {
    byId("notice").textContent = message;
    byId("notice").hidden = !message;
  }

  function logout() {
    session++;
    clearTimeout(pollTimer);
    pendingRequest = null;
    generate.reset();
    submit.disabled = true;
    byId("confirmation").textContent = "";
    token = null;
    form.reset();
    byId("dashboard").hidden = true;
    byId("welcome").hidden = false;
    for (const id of ["email", "balance", "reserved", "available", "credits", "jobs"]) {
      byId(id).replaceChildren();
    }
    notify("");
  }

  async function api(path, body, key) {
    const epoch = session;
    const headers = {};
    if (key) headers["Idempotency-Key"] = key;
    if (token) headers.Authorization = "Bearer " + token;
    if (body) headers["Content-Type"] = "application/json";
    const response = await fetch("/api/" + path, {
      method: body ? "POST" : "GET", headers, body: JSON.stringify(body),
      cache: "no-store", redirect: "error",
    });
    const data = await response.json();
    if (epoch !== session) throw new DOMException("Signed out", "AbortError");
    if (!response.ok) {
      if (response.status === 401 && token) {
        logout();
        throw new Error("Session expired. Please sign in again.");
      }
      throw new Error(data.error?.message || "Request failed");
    }
    return data;
  }

  function report(error) {
    if (error.name !== "AbortError") notify(error.message);
  }

  async function loadPage(id, offset = 0) {
    const list = byId(id);
    const [prev, next] = list.nextElementSibling.querySelectorAll("button");
    prev.disabled = next.disabled = true;
    const path = id === "jobs" ? "jobs" : "credits/history";
    const rows = await api(path + "?limit=6&offset=" + offset);
    pages[id] = offset;
    list.replaceChildren();
    if (!rows.length) {
      const empty = document.createElement("li");
      empty.textContent = id === "jobs" ? "No jobs yet." : "No transactions yet.";
      list.append(empty);
    }
    for (const row of rows.slice(0, 5)) {
      const item = document.createElement("li");
      const label = document.createElement("span");
      const value = document.createElement("b");
      const date = new Date(row.created_at).toLocaleString();
      if (id === "jobs") {
        label.textContent = row.id.slice(0, 8) + " · " + date;
        value.dataset.state = row.status;
        value.textContent = row.status + " · attempt " + row.attempt_count;
        if (row.result_ref) label.textContent += " · Simulated result " + row.result_ref;
        if (row.failure) label.textContent += " · " + row.failure;
      } else {
        label.textContent = row.kind + " · " + date;
        const signed = n => (n > 0 ? "+" : "") + n;
        value.textContent = signed(row.balance_delta) + " total / " +
          signed(row.reserved_delta) + " reserved";
      }
      item.append(label, value);
      list.append(item);
    }
    prev.disabled = offset === 0;
    next.disabled = rows.length <= 5;
    prev.onclick = () => loadPage(id, offset - 5).catch(report);
    next.onclick = () => loadPage(id, offset + 5).catch(report);
  }

  async function refresh(reset = false) {
    clearTimeout(pollTimer);
    const epoch = session;
    try {
      const active = await api("jobs?limit=100");
      await Promise.all(["credits", "jobs"].map(id => loadPage(id, reset ? 0 : pages[id])));
      const credits = await api("credits/balance");
      if (epoch !== session) return;
      for (const id of ["balance", "reserved", "available"]) byId(id).textContent = credits[id];
      submit.disabled = !pendingRequest && credits.available < generationCost;
      if (active.some(job => ["PENDING", "QUEUED", "PROCESSING"].includes(job.status))) {
        pollTimer = setTimeout(refresh, 3000);
      }
    } catch (error) {
      if (epoch === session && token) {
        report(error);
        pollTimer = setTimeout(refresh, 8000);
      }
    }
  }

  let sending = false;
  generate.onsubmit = async event => {
    event.preventDefault();
    const prompt = byId("prompt").value.trim();
    if (!prompt || sending) return;
    if (pendingRequest?.prompt !== prompt) pendingRequest = {prompt, key: crypto.randomUUID()};
    const epoch = session;
    sending = true;
    submit.disabled = true;
    byId("prompt").readOnly = true;
    try {
      const result = await api("generate", {prompt}, pendingRequest.key);
      pendingRequest = null;
      generate.reset();
      byId("confirmation").textContent = "Accepted · " + result.job_id.slice(0, 8) +
        " · Track the simulation in Job history.";
      await refresh(true);
    } catch (error) {
      if (epoch === session) {
        byId("confirmation").textContent = error.message + " · Retry unchanged to reuse this request.";
        submit.disabled = false;
      }
    } finally {
      byId("prompt").readOnly = false;
      sending = false;
    }
  };

  form.onsubmit = async event => {
    event.preventDefault();
    const credentials = Object.fromEntries(new FormData(form));
    const buttons = form.querySelectorAll("button");
    buttons.forEach(button => button.disabled = true);
    notify("");
    try {
      if (event.submitter?.value === "register") await api("auth/register", credentials);
      token = (await api("auth/login", credentials)).access_token;
      form.reset();
      const profile = await api("auth/me");
      generationCost = (await api("generation-cost")).credits;
      byId("cost").textContent = generationCost + " credits per successful simulation";
      byId("email").textContent = profile.email;
      await refresh(true);
      if (!token) return;
      byId("welcome").hidden = true;
      byId("dashboard").hidden = false;
    } catch (error) {
      logout();
      report(error);
    } finally {
      buttons.forEach(button => button.disabled = false);
    }
  };
  // Enable credentials only after installing the handler that prevents native submission.
  for (const field of form.elements) field.disabled = false;
  byId("logout").onclick = logout;
  window.addEventListener("pagehide", logout);
})();
