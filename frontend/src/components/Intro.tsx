import { useEffect, useRef, useState } from "react";

export function Intro({ onDone }: { onDone: () => void }) {
  const player = useRef<HTMLVideoElement>(null);
  const [issue, setIssue] = useState<"blocked" | "failed" | "stalled" | null>(null);
  const [leaving, setLeaving] = useState(false);
  const onDoneRef = useRef(onDone);
  useEffect(() => { onDoneRef.current = onDone; }, [onDone]);

  useEffect(() => {
    const video = player.current!;
    let active = true;
    let timer: number;
    const watch = () => {
      window.clearTimeout(timer);
      if (!video.ended) timer = window.setTimeout(() => setIssue(current => current ?? "stalled"), 10000);
    };
    const advanced = () => {
      if (!video.paused && !video.ended) {
        setIssue(null);
        watch();
      }
    };
    const failed = () => { window.clearTimeout(timer); setIssue("failed"); };
    const ended = () => {
      window.clearTimeout(timer);
      setIssue(null);
      setLeaving(true);
      timer = window.setTimeout(() => onDoneRef.current(),
        window.matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 200);
    };
    video.addEventListener("timeupdate", advanced);
    video.addEventListener("playing", advanced);
    video.addEventListener("loadstart", watch);
    video.addEventListener("error", failed);
    video.addEventListener("ended", ended);
    watch();
    video.play().catch(error => {
      if (!active || error.name === "AbortError") return;
      window.clearTimeout(timer);
      setIssue(error.name === "NotAllowedError" ? "blocked" : "failed");
    });
    return () => {
      active = false;
      window.clearTimeout(timer);
      video.removeEventListener("timeupdate", advanced);
      video.removeEventListener("playing", advanced);
      video.removeEventListener("loadstart", watch);
      video.removeEventListener("error", failed);
      video.removeEventListener("ended", ended);
    };
  }, []);

  function retry() {
    const video = player.current!;
    if (issue !== "blocked") video.load();
    setIssue(null);
    video.play().catch(() => setIssue("failed"));
  }

  return (
    <main className={leaving ? "intro is-leaving" : "intro"} aria-label="CrediVault introduction">
      <video ref={player} aria-label="CrediVault shield and vault logo reveal" playsInline
        preload="auto" disablePictureInPicture disableRemotePlayback onContextMenu={event => event.preventDefault()}
        src="./brand/credivault-intro.mp4" />
      {issue && <div className="intro-recovery" role="status">
        <p>{issue === "blocked" ? "Play the introduction with sound to continue." :
          issue === "failed" ? "The introduction could not play. Retry or open the preview in Chrome or Edge." :
          "The introduction is taking longer to load. You can retry playback."}</p>
        <button onClick={retry}>{issue === "blocked" ? "Play introduction" : "Retry playback"}</button>
      </div>}
    </main>
  );
}
