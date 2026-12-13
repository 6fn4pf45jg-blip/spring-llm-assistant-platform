import { FormEvent, useState } from "react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Input, Label, Textarea } from "@/components/ui/Field";
import { EmptyState, ErrorState } from "@/components/states";
import { useApi } from "@/hooks/useApi";
import { api } from "@/services/api";

type PromptItem = { id: number; name: string; body: string };
type CompareResult = {
  id: number;
  answer_a: string;
  answer_b: string;
  metrics: Record<string, unknown>;
};

export function EvaluationPage() {
  const prompts = useApi<{ items: PromptItem[] }>(() => api.get("/api/prompts"), []);
  const [name, setName] = useState("Support v1");
  const [body, setBody] = useState("Используй только факты из контекста.\nКонтекст: {context}\nВопрос: {question}");
  const [promptA, setPromptA] = useState("Ответь кратко по контексту.");
  const [promptB, setPromptB] = useState("Используй только факты из контекста. Если данных нет, скажи об этом.");
  const [question, setQuestion] = useState("В течение какого времени можно запросить возврат?");
  const [context, setContext] = useState("");
  const [gold, setGold] = useState("");
  const [result, setResult] = useState<CompareResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function savePrompt(event: FormEvent) {
    event.preventDefault();
    await api.post("/api/prompts", { name, body });
    await prompts.reload();
  }

  async function compare(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError(null);
    try {
      setResult(
        await api.post("/api/prompts/compare", {
          question,
          context,
          prompt_a: promptA,
          prompt_b: promptB,
          gold_answer: gold,
        }),
      );
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  }

  function exportResult() {
    if (!result) return;
    const blob = new Blob([JSON.stringify(result, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `prompt-eval-${result.id}.json`;
    link.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-semibold">Оценка промптов</h2>
        <p className="text-sm text-muted">Метрики считаются только при наличии ответа модели и, для correctness, эталона.</p>
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <Card className="p-5">
          <form onSubmit={savePrompt} className="space-y-3">
            <div>
              <Label>Название</Label>
              <Input value={name} onChange={(e) => setName(e.target.value)} />
            </div>
            <div>
              <Label>Текст промпта</Label>
              <Textarea rows={6} value={body} onChange={(e) => setBody(e.target.value)} />
            </div>
            <Button type="submit">Сохранить</Button>
          </form>
          <div className="mt-5 space-y-2 text-sm">
            {prompts.data?.items.map((item) => (
              <button
                key={item.id}
                className="block w-full rounded-lg border border-line px-3 py-2 text-left"
                onClick={() => { setName(item.name); setBody(item.body); setPromptA(item.body); }}
              >
                {item.name}
              </button>
            ))}
          </div>
        </Card>
        <Card className="p-5">
          <form onSubmit={compare} className="space-y-3">
            <div>
              <Label>Промпт A</Label>
              <Textarea rows={3} value={promptA} onChange={(e) => setPromptA(e.target.value)} />
            </div>
            <div>
              <Label>Промпт B</Label>
              <Textarea rows={3} value={promptB} onChange={(e) => setPromptB(e.target.value)} />
            </div>
            <div>
              <Label>Вопрос</Label>
              <Input value={question} onChange={(e) => setQuestion(e.target.value)} />
            </div>
            <div>
              <Label>Контекст</Label>
              <Textarea rows={3} value={context} onChange={(e) => setContext(e.target.value)} />
            </div>
            <div>
              <Label>Эталонный ответ (необязательно)</Label>
              <Input value={gold} onChange={(e) => setGold(e.target.value)} />
            </div>
            <Button type="submit" disabled={loading}>{loading ? "Сравниваем…" : "Сравнить"}</Button>
          </form>
        </Card>
      </div>
      {error && <ErrorState message={error} />}
      {result ? (
        <Card className="p-5 space-y-4">
          <div className="flex justify-between">
            <p className="font-medium">Результат</p>
            <Button variant="outline" onClick={exportResult}>Экспорт JSON</Button>
          </div>
          <div className="grid gap-4 md:grid-cols-2">
            <div>
              <p className="text-sm text-muted">Ответ A</p>
              <p className="mt-2 whitespace-pre-wrap text-sm">{result.answer_a}</p>
            </div>
            <div>
              <p className="text-sm text-muted">Ответ B</p>
              <p className="mt-2 whitespace-pre-wrap text-sm">{result.answer_b}</p>
            </div>
          </div>
          <pre className="overflow-auto rounded-xl bg-canvas p-4 text-xs">{JSON.stringify(result.metrics, null, 2)}</pre>
        </Card>
      ) : (
        <EmptyState title="Нет сравнения" text="Запустите сравнение, когда LLM-провайдер доступен." />
      )}
    </div>
  );
}
