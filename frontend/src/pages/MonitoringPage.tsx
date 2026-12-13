import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Card } from "@/components/ui/Card";
import { EmptyState, ErrorState, LoadingState } from "@/components/states";
import { useApi } from "@/hooks/useApi";
import { api } from "@/services/api";

type Monitoring = {
  requests: number;
  errors: number;
  average_latency_ms: number | null;
  model_usage: { model: string; count: number }[];
  history: {
    id: number;
    created_at: string;
    question: string;
    model: string;
    latency_ms: number;
    success: boolean;
    error: string;
  }[];
  langfuse_configured: boolean;
  api_cost: number | null;
  api_cost_note: string;
};

export function MonitoringPage() {
  const { data, error, loading } = useApi<Monitoring>(() => api.get("/api/monitoring"), []);
  if (loading) return <LoadingState />;
  if (error) return <ErrorState message={error} />;
  if (!data) return null;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-semibold">Мониторинг</h2>
        <p className="text-sm text-muted">
          Langfuse: {data.langfuse_configured ? "подключён" : "не настроен"}. {data.api_cost_note}
        </p>
      </div>
      <div className="grid gap-4 md:grid-cols-3">
        <Card className="p-5"><p className="text-sm text-muted">Запросы</p><p className="mt-2 text-2xl font-semibold">{data.requests}</p></Card>
        <Card className="p-5"><p className="text-sm text-muted">Ошибки</p><p className="mt-2 text-2xl font-semibold">{data.errors}</p></Card>
        <Card className="p-5"><p className="text-sm text-muted">Latency</p><p className="mt-2 text-2xl font-semibold">{data.average_latency_ms === null ? "Нет данных" : `${Math.round(data.average_latency_ms)} мс`}</p></Card>
      </div>
      <Card className="p-5">
        <p className="font-medium">Использование моделей</p>
        {data.model_usage.length === 0 ? (
          <div className="mt-4"><EmptyState title="Нет usage" text="Статистика появится после запросов." /></div>
        ) : (
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.model_usage}>
                <XAxis dataKey="model" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="count" fill="#4338CA" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </Card>
      <Card className="p-5">
        <p className="font-medium">История выполнения</p>
        {data.history.length === 0 ? (
          <div className="mt-4"><EmptyState title="История пуста" text="Трассы запросов появятся после /ask." /></div>
        ) : (
          <div className="mt-4 divide-y divide-line">
            {data.history.map((item) => (
              <div key={item.id} className="py-3 text-sm">
                <p>{item.question}</p>
                <p className="text-xs text-muted">
                  {item.model} · {Math.round(item.latency_ms)} мс · {item.success ? "ok" : item.error}
                </p>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
