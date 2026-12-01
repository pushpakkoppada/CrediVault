const portraitNames = {
  short: new Set(["pushpak", "rakesh", "maruti", "dev", "vivek", "karthik", "rahul", "arjun"]),
  long: new Set(["asha", "riya", "mira", "priya", "ananya", "kavya", "harika", "sravani"]),
};

export function GreetingAvatar({ name }: { name: string }) {
  const normalized = name.trim().toLowerCase();
  const givenName = normalized === "thati rakesh" ? "rakesh" : normalized.split(/\s+/, 1)[0];
  const style = portraitNames.short.has(givenName) ? "short" : portraitNames.long.has(givenName) ? "long" : "neutral";
  return <span className="greeting-avatar" data-portrait={style} aria-hidden="true">
    <img src={`./brand/sculpted/portrait-${normalized === "harsha maddula" ? "harsha" : style}.png`} alt="" />
  </span>;
}
