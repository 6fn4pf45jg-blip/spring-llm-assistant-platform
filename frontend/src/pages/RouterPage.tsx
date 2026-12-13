import { FormEvent, useState } from "react";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Textarea } from "@/components/ui/Field";
import { EmptyState, ErrorState, LoadingState } from "@/components/states";
import { useApi } from "@/hooks/useApi";
import { api } from "@/services/api";

type RouterInfo = {
  active_provider: string;
  active_available: boolean;
  models: { provider: string; model: string; available: boolean }[];
  rules: { name: string; description: string }[];
  usage: { model: string; count: number }[];
};

export function RouterPage() {
  const { data, error, loading } = useApi<RouterInfo>(() => api.get("/api/router"), []);
  const [question, setQuestion] = useState("");
  const [preview, setPreview] = useState<{
    query_type: string;
    selected_model: string;
    provider: string;
    reason: string;
  } | null>(null);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setPreview(await api.post("/api/router/preview", { question }));
  }

  if (loading) return <LoadingState />;
  if (error) return <ErrorState message={error} />;
  if (!data) return null;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-semibold">LLM Router</h2>
        <p className="text-sm text-muted">
          Текущий провайдер: {data.active_provider} · {data.active_available ? "доступен" : "retrieval-only"}
        </p>
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <Card className="p-5">
          <p className="font-medium">Доступные модели</p>
          <ul className="mt-4 space-y-3 text-sm">
            {data.models.map((item) => (
              <li key={`${item.provider}-${item.model}`} className="flex justify-between">
                <span>{item.provider} / {item.model}</span>
                <span className="text-muted">{item.available ? "ready" : "offline"}</span>
              </li>
            ))}
          </ul>
          <p className="mt-4 text-sm text-muted">
            Новый провайдер подключается через LLMProvider в backend и переменные окружения. Ключи на frontend не передаются.
          </p>
        </Card>
        <Card className="p-5">
          <p className="font-medium">Правила выбора</p>
          <ul className="mt-4 space-y-3 text-sm text-muted">
            {data.rules.map((rule) => (
              <li key={rule.name}><span className="font-medium text-ink">{rule.name}.</span> {rule.description}</li>
            ))}
          </ul>
        </Card>
      </div>
      <Card className="p-5">
        <form onSubmit={onSubmit} className="space-y-3">
          <Textarea rows={4} value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="Проверить маршрут запроса" />
          <Button type="submit">Показать выбор модели</Button>
        </form>
        {preview && (
          <div className="mt-4 text-sm">
            <p>Тип: {preview.query_type}</p>
            <p>Модель: {preview.selected_model}</p>
            <p className="text-muted">{preview.reason}</p>
          </div>
        )}
      </Card>
      <Card className="p-5">
        <p className="font-medium">Использование моделей</p>
        {data.usage.length === 0 ? (
          <div className="mt-4"><EmptyState title="Нет статистики" text="Данные появятся после реальных запросов." /></div>
        ) : (
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.usage}>
                <XAxis dataKey="model" tick={{ fontSize: 12 }} />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="count" fill="#4338CA" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </Card>
    </div>
  );
}
