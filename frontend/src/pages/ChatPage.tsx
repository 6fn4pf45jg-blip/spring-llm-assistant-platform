import { FormEvent, useState } from "react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Textarea } from "@/components/ui/Field";
import { ErrorState } from "@/components/states";
import { api } from "@/services/api";
import type { AskResponse } from "@/types/api";

type Message = {
  role: "user" | "assistant";
  content: string;
  meta?: AskResponse;
};

export function ChatPage() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [openSource, setOpenSource] = useState<string | null>(null);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    const text = question.trim();
    if (!text || loading) return;
    setError(null);
    setQuestion("");
    setMessages((current) => [...current, { role: "user", content: text }]);
    setLoading(true);
    try {
      const response = await api.post<AskResponse>("/api/ask", { question: text });
      setMessages((current) => [...current, { role: "assistant", content: response.answer, meta: response }]);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mx-auto flex h-[calc(100vh-8rem)] max-w-4xl flex-col">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-semibold">AI Chat</h2>
          <p className="text-sm text-muted">RAG-ассистент по базе знаний</p>
        </div>
        <Button variant="outline" onClick={() => { setMessages([]); setError(null); }}>
          Новый диалог
        </Button>
      </div>
      <Card className="flex min-h-0 flex-1 flex-col overflow-hidden">
        <div className="flex-1 space-y-4 overflow-y-auto p-5">
          {messages.length === 0 && !loading && (
            <p className="pt-16 text-center text-sm text-muted">
              Задайте вопрос по политике поддержки, оплате или возврату.
            </p>
          )}
          {messages.map((message, index) => (
            <div key={index} className={message.role === "user" ? "ml-auto max-w-[85%]" : "max-w-[92%]"}>
              <div
                className={
                  message.role === "user"
                    ? "rounded-2xl bg-accent px-4 py-3 text-sm text-white"
                    : "rounded-2xl bg-canvas px-4 py-3 text-sm"
                }
              >
                <p className="whitespace-pre-wrap">{message.content}</p>
              </div>
              {message.meta && (
                <div className="mt-3 space-y-3">
                  <p className="text-xs text-muted">
                    Модель: {message.meta.selected_model} · {Math.round(message.meta.latency_ms)} мс
                    {message.meta.retrieval_only ? " · retrieval-only" : ""}
                  </p>
                  <div className="rounded-xl border border-line p-3">
                    <p className="text-xs font-medium uppercase tracking-wide text-muted">Источники</p>
                    {message.meta.sources.length === 0 ? (
                      <p className="mt-2 text-sm text-muted">Источники не найдены.</p>
                    ) : (
                      <ul className="mt-2 space-y-2">
                        {message.meta.sources.map((source) => {
                          const key = `${index}-${source.document_id}`;
                          return (
                            <li key={key}>
                              <button
                                className="text-left text-sm text-accent"
                                onClick={() => setOpenSource((current) => (current === key ? null : key))}
                              >
                                {source.source}
                              </button>
                              {openSource === key && (
                                <p className="mt-1 whitespace-pre-wrap text-sm text-muted">{source.text}</p>
                              )}
                            </li>
                          );
                        })}
                      </ul>
                    )}
                  </div>
                </div>
              )}
            </div>
          ))}
          {loading && <p className="text-sm text-muted">Ищем фрагменты и формируем ответ…</p>}
        </div>
        <form onSubmit={onSubmit} className="border-t border-line p-4">
          {error && <div className="mb-3"><ErrorState message={error} /></div>}
          <Textarea rows={3} value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="Введите вопрос" />
          <div className="mt-3 flex justify-end">
            <Button type="submit" disabled={loading}>Отправить</Button>
          </div>
        </form>
      </Card>
    </div>
  );
}
