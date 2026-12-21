const VALID_COMPONENTS = new Set([
  "jre-legacy", "java-runtime-alpha", "java-runtime-beta",
  "java-runtime-gamma", "java-runtime-delta", "java-runtime-epsilon",
]);

export function resolveJavaRuntimeTarget(javaVersion, minecraftVersion = "") {
  const component = String(javaVersion?.component || "").trim();
  const major = Number(javaVersion?.majorVersion || 0);
  // Mojang's version JSON is authoritative; 1.18 and 1.19 both use Java 17,
  // but they identify different runtime packages.
  if (component) {
    if (VALID_COMPONENTS.has(component)) return component;
    throw new Error("Minecraft " + (minecraftVersion || "выбранной версии") +
      " указал неизвестный компонент Java: " + component + ".");
  }
  if (major === 8) return "jre-legacy";
  if (major === 16) return "java-runtime-alpha";
  if (major === 17) return /^1\.18(?:\.|$)/.test(String(minecraftVersion))
    ? "java-runtime-beta" : "java-runtime-gamma";
  if (major === 21) return "java-runtime-delta";
  if (major >= 25) return "java-runtime-epsilon";
  throw new Error("Для Minecraft " + (minecraftVersion || "выбранной версии") +
    " не удалось определить подходящую Java (требуется версия " + (major || "не указана") +
    "). Обнови каталог версий лаунчера.");
}
