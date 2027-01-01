"use strict";
const element = id => document.getElementById(id);
const submit = element("generate").querySelector("button");
let balance = 100;

function showStudio(active) {
  element("welcome").hidden = active;
  element("dashboard").hidden = !active;
  (active ? element("prompt") : element("open")).focus({preventScroll:true});
  window.scrollTo(0, 0);
}

function update(held) {
  element("balance").textContent = balance;
  element("reserved").textContent = held;
  element("available").textContent = balance - held;
  submit.disabled = held > 0 || balance < 10;
}

function record(list, description, value) {
  const row = document.createElement("li");
  const label = document.createElement("span");
  const detail = document.createElement("b");
  label.textContent = description;
  detail.textContent = value;
  row.append(label, detail);
  element(list).prepend(row);
  return detail;
}

element("open").onclick = () => showStudio(true);
element("logout").onclick = () => showStudio(false);
element("generate").onsubmit = event => {
  event.preventDefault();
  const scene = element("prompt").value.trim();
  const notice = element("confirmation");
  if (submit.disabled) return;
  if (!scene) {
    notice.textContent = "Enter a scene description.";
    return;
  }
  update(10);
  record("credits", "Reservation", "10 held");
  const job = record("jobs", scene, "QUEUED");
  notice.textContent = "Queued · 10 credits reserved.";
  setTimeout(() => {
    job.textContent = "PROCESSING";
    notice.textContent = "Processing your simulated job…";
  }, 1500);
  setTimeout(() => {
    balance -= 10;
    job.textContent = job.dataset.state = "SUCCEEDED";
    record("credits", "Settlement", "−10 credits");
    update(0);
    notice.textContent = "Simulation complete · 10 credits spent." +
      (balance ? "" : " Refresh to reset your demo balance.");
  }, 6000);
};
update(0);
record("credits", "Initial allocation", "+100 credits");
