import { Area, AreaChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Card } from "@/components/ui/Card";
import { EmptyState, ErrorState, LoadingState } from "@/components/states";
import { useApi } from "@/hooks/useApi";
import { api } from "@/services/api";
import type { DashboardData } from "@/types/api";

function formatMs(value: number | null) {
  if (value === null) return "Нет данных";
  return `${Math.round(value)} мс`;
}

export function DashboardPage() {
  const { data, error, loading } = useApi<DashboardData>(() => api.get("/api/dashboard"), []);

  if (loading) return <LoadingState label="Собираем показатели платформы…" />;
  if (error) return <ErrorState message={error} />;
  if (!data) return <EmptyState title="Нет данных" text="Backend не вернул показатели дашборда." />;

  const cards = [
    { label: "Обработанные запросы", value: String(data.processed_queries) },
    { label: "Документы в базе", value: String(data.knowledge_documents) },
    { label: "Средняя задержка", value: formatMs(data.average_latency_ms) },
    {
      label: "Успешные ответы",
      value: data.success_rate === null ? "Нет данных" : `${Math.round(data.success_rate * 100)}%`,
    },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-semibold">Обзор</h2>
        <p className="mt-1 text-sm text-muted">Показатели построены только по фактическим записям backend.</p>
      </div>
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {cards.map((card) => (
          <Card key={card.label} className="p-5">
            <p className="text-sm text-muted">{card.label}</p>
            <p className="mt-3 text-2xl font-semibold">{card.value}</p>
          </Card>
        ))}
      </div>
      <div className="grid gap-4 xl:grid-cols-3">
        <Card className="p-5 xl:col-span-2">
          <p className="text-sm font-medium">Запросы по дням</p>
          {data.requests_over_time.length === 0 ? (
            <EmptyState title="Пока нет истории" text="График появится после первых обращений к /ask." />
          ) : (
            <div className="mt-4 h-64">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={data.requests_over_time}>
                  <XAxis dataKey="date" tick={{ fontSize: 12 }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Area type="monotone" dataKey="count" stroke="#4338CA" fill="#4338CA" fillOpacity={0.12} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>
        <Card className="p-5">
          <p className="text-sm font-medium">Состояние системы</p>
          <p className="mt-2 text-sm text-muted">Активная модель: {data.active_model}</p>
          <ul className="mt-4 space-y-3 text-sm">
            {Object.entries(data.components).map(([name, item]) => (
              <li key={name} className="flex items-center justify-between">
                <span className="capitalize">{name}</span>
                <span className={item.ok ? "text-emerald-600" : "text-muted"}>{item.ok ? "online" : "offline"}</span>
              </li>
            ))}
          </ul>
        </Card>
      </div>
      <Card className="p-5">
        <p className="text-sm font-medium">Последние обращения</p>
        {data.recent_queries.length === 0 ? (
          <div className="mt-4">
            <EmptyState title="Обращений ещё нет" text="Откройте AI Chat и задайте первый вопрос." />
          </div>
        ) : (
          <div className="mt-4 divide-y divide-line">
            {data.recent_queries.map((item) => (
              <div key={item.id} className="flex flex-col gap-1 py-3 md:flex-row md:items-center md:justify-between">
                <p className="max-w-3xl text-sm">{item.question}</p>
                <p className="text-xs text-muted">
                  {item.model} · {Math.round(item.latency_ms)} мс
                </p>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
