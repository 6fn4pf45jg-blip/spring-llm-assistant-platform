import { FormEvent, useState } from "react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Textarea } from "@/components/ui/Field";
import { EmptyState, ErrorState, LoadingState } from "@/components/states";
import { useApi } from "@/hooks/useApi";
import { api } from "@/services/api";

type History = {
  items: {
    id: number;
    created_at: string;
    text: string;
    priority: string;
    confidence: number;
    probabilities: Record<string, number>;
    latency_ms: number;
  }[];
};

export function ClassifyPage() {
  const status = useApi<{ available: boolean; message: string | null }>(() => api.get("/api/classifier"), []);
  const history = useApi<History>(() => api.get("/api/classify/history"), []);
  const [text, setText] = useState("");
  const [result, setResult] = useState<{
    priority: string;
    confidence: number;
    probabilities: Record<string, number>;
    latency_ms: number;
  } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const payload = await api.post<{
        priority: string;
        confidence: number;
        probabilities: Record<string, number>;
        latency_ms: number;
      }>("/api/classify", { text });
      setResult(payload);
      await history.reload();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  }

  if (status.loading) return <LoadingState />;
  if (status.error) return <ErrorState message={status.error} />;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-semibold">Классификация обращений</h2>
        <p className="text-sm text-muted">BERT определяет срочность: normal или urgent.</p>
      </div>
      {!status.data?.available && (
        <ErrorState message={status.data?.message || "Модель не обучена."} />
      )}
      <Card className="p-5">
        <form onSubmit={onSubmit} className="space-y-3">
          <Textarea rows={5} value={text} onChange={(e) => setText(e.target.value)} placeholder="Текст обращения" />
          <Button type="submit" disabled={loading || !status.data?.available}>Классифицировать</Button>
        </form>
        {error && <div className="mt-4"><ErrorState message={error} /></div>}
        {result && (
          <div className="mt-5 grid gap-3 md:grid-cols-3">
            <div>
              <p className="text-sm text-muted">Класс</p>
              <p className="text-xl font-semibold">{result.priority}</p>
            </div>
            <div>
              <p className="text-sm text-muted">Уверенность</p>
              <p className="text-xl font-semibold">{(result.confidence * 100).toFixed(1)}%</p>
            </div>
            <div>
              <p className="text-sm text-muted">Инференс</p>
              <p className="text-xl font-semibold">{Math.round(result.latency_ms)} мс</p>
            </div>
            {result.probabilities && (
              <div className="md:col-span-3 text-sm text-muted">
                {Object.entries(result.probabilities).map(([key, value]) => (
                  <span key={key} className="mr-4">{key}: {(value * 100).toFixed(1)}%</span>
                ))}
              </div>
            )}
          </div>
        )}
      </Card>
      <Card className="p-5">
        <p className="font-medium">История</p>
        {history.data?.items.length ? (
          <div className="mt-4 divide-y divide-line">
            {history.data.items.map((item) => (
              <div key={item.id} className="py-3">
                <p className="text-sm">{item.text}</p>
                <p className="mt-1 text-xs text-muted">
                  {item.priority} · {(item.confidence * 100).toFixed(1)}% · {Math.round(item.latency_ms)} мс
                </p>
              </div>
            ))}
          </div>
        ) : (
          <div className="mt-4">
            <EmptyState title="История пуста" text="Классификации появятся после успешного инференса." />
          </div>
        )}
      </Card>
    </div>
  );
}
