// Exercise the shipped bundle with a file: URL and unavailable browser storage.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { setTimeout as pause } from "node:timers/promises";
import { pathToFileURL } from "node:url";
import { JSDOM } from "jsdom";

const entry = process.argv[2] ? pathToFileURL(resolve(process.argv[2])) : new URL("../../Open-CrediVault.html", import.meta.url);
const dom = new JSDOM(readFileSync(entry, "utf8"), { url: entry.href, runScripts: "outside-only", pretendToBeVisual: true });
const { window } = dom;
const { document } = window;
async function find(selector) {
  for (let attempt = 0; attempt < 100; attempt++) {
    const el = document.querySelector(selector);
    if (el) return el;
    await pause(20);
  }
  throw new Error(`Missing preview element: ${selector}`);
}
try {
  window.matchMedia = () => ({ matches: false });
  const playback = Promise.withResolvers();
  window.HTMLMediaElement.prototype.play = async () => { playback.resolve(); };
  Object.assign(window, { TextEncoder, TextDecoder, Request, Response, Headers });
  window.eval(document.querySelector('script[type="module"]').textContent);
  assert.equal((await find("h1")).textContent, "Understand how a loan application is reviewed.");
  document.querySelector('a[href="/login"]').dispatchEvent(new window.MouseEvent("click", { bubbles: true, cancelable: true, button: 0 }));
  const video = await find("video");
  assert.ok(video.src.startsWith("data:video/mp4;base64,"));
  assert.equal(document.querySelector(".intro-progress"), null);
  assert.equal(Buffer.from(video.src.split(",")[1], "base64").subarray(4, 8).toString(), "ftyp");
  await Promise.race([playback.promise, pause(3000).then(() => { throw new Error("Intro playback did not start"); })]);
  video.dispatchEvent(new window.Event("ended"));
  assert.equal((await find("h1")).textContent, "Portal sign-in");
  assert.ok(document.querySelector("img.brand-logo").src.startsWith("data:image/png;base64,"));
  assert.equal(document.querySelector("#password").matches(":disabled"), true);
  document.querySelector('input[value="staff"]').click();
  await pause(30);
  assert.equal(document.querySelector("#email").placeholder, "Staff email address");
  const signIn = document.querySelector(".primary-button");
  assert.equal(signIn.textContent.trim(), "Sign in");
  assert.equal(signIn.disabled, true);
  assert.equal(document.querySelector(".access-guide-button, .demo-portal-entry"), null);
  console.log("Portable file preview passed: public home, intro playback, transition, original logo, disabled sign-in, staff selection.");
} finally {
  window.close();
}
