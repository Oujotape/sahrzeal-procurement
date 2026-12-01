import { useEffect, useState } from "react";

import { fetchHealth } from "./api/client";

type ApiState = "checking" | "online" | "offline";

export default function App() {
  const [state, setState] = useState<ApiState>("checking");

  useEffect(() => {
    fetchHealth()
      .then(() => setState("online"))
      .catch(() => setState("offline"));
  }, []);

  const label: Record<ApiState, string> = {
    checking: "Verificando API...",
    online: "API online",
    offline: "API offline",
  };

  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-3 bg-slate-950 text-slate-100">
      <h1 className="text-4xl font-semibold tracking-tight">Sahrzeal</h1>
      <p className="text-slate-400">Compras corporativas com agente de IA</p>
      <span
        className={
          "rounded-full px-3 py-1 text-sm " +
          (state === "online"
            ? "bg-emerald-500/20 text-emerald-300"
            : state === "offline"
              ? "bg-rose-500/20 text-rose-300"
              : "bg-slate-700 text-slate-300")
        }
      >
        {label[state]}
      </span>
    </main>
  );
}
