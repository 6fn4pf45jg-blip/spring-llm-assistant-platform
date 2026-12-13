import { NavLink, Outlet } from "react-router-dom";
import {
  Activity,
  BookOpen,
  Bot,
  FlaskConical,
  LayoutDashboard,
  MessageSquare,
  Moon,
  Route,
  Scale,
  Sun,
} from "lucide-react";
import { useEffect, useState } from "react";
import { cn } from "@/lib/cn";

const links = [
  { to: "/", label: "Обзор", icon: LayoutDashboard },
  { to: "/chat", label: "AI Chat", icon: MessageSquare },
  { to: "/knowledge", label: "База знаний", icon: BookOpen },
  { to: "/classify", label: "Классификация", icon: Scale },
  { to: "/router", label: "LLM Router", icon: Route },
  { to: "/evaluation", label: "Промпты", icon: FlaskConical },
  { to: "/lora", label: "LoRA", icon: Bot },
  { to: "/monitoring", label: "Мониторинг", icon: Activity },
];

export function AppLayout() {
  const [dark, setDark] = useState(() => localStorage.getItem("spring-theme") === "dark");
  const [open, setOpen] = useState(false);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
    localStorage.setItem("spring-theme", dark ? "dark" : "light");
  }, [dark]);

  return (
    <div className="min-h-screen bg-canvas text-ink">
      <div className="mx-auto flex min-h-screen max-w-[1440px]">
        <aside
          className={cn(
            "fixed inset-y-0 z-20 w-64 border-r border-line bg-surface p-5 transition md:static md:translate-x-0",
            open ? "translate-x-0" : "-translate-x-full md:translate-x-0",
          )}
        >
          <div className="mb-8">
            <p className="text-xs uppercase tracking-[0.2em] text-muted">Spring</p>
            <h1 className="mt-1 text-lg font-semibold">LLM Assistant</h1>
          </div>
          <nav className="space-y-1">
            {links.map((link) => (
              <NavLink
                key={link.to}
                to={link.to}
                end={link.to === "/"}
                onClick={() => setOpen(false)}
                className={({ isActive }) =>
                  cn(
                    "flex items-center gap-3 rounded-xl px-3 py-2 text-sm transition",
                    isActive ? "bg-canvas font-medium text-accent" : "text-muted hover:bg-canvas hover:text-ink",
                  )
                }
              >
                <link.icon size={18} />
                {link.label}
              </NavLink>
            ))}
          </nav>
        </aside>
        <div className="flex min-w-0 flex-1 flex-col">
          <header className="flex items-center justify-between border-b border-line bg-surface px-4 py-3 md:px-8">
            <button className="rounded-lg border border-line px-3 py-1.5 text-sm md:hidden" onClick={() => setOpen((v) => !v)}>
              Меню
            </button>
            <p className="hidden text-sm text-muted md:block">Интеллектуальная поддержка клиентов</p>
            <button
              className="inline-flex items-center gap-2 rounded-lg border border-line px-3 py-1.5 text-sm"
              onClick={() => setDark((v) => !v)}
            >
              {dark ? <Sun size={16} /> : <Moon size={16} />}
              {dark ? "Светлая" : "Тёмная"}
            </button>
          </header>
          <main className="flex-1 p-4 md:p-8">
            <Outlet />
          </main>
        </div>
      </div>
    </div>
  );
}
